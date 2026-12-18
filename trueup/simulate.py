"""Simulated data for one commercial site (demo only, not real metering data).

Two data sets are produced:
1. Monthly utility billing (kWh) with heating and cooling degree-days (base 65 F),
   12 baseline months (Jan-Dec 2024) and 12 reporting months (Feb 2025-Jan 2026).
   The retrofit (lighting + HVAC controls) is installed in Jan 2025, which is excluded.
2. One week of 15-minute kW / kVAR interval data before and one week after an
   automatic (switched) capacitor bank is added.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 20261218

# Typical monthly degree-days for a US Midwest climate (base 65 F), used as the mean
NORMAL_HDD = [1200, 1000, 820, 480, 220, 40, 5, 10, 90, 390, 720, 1080]
NORMAL_CDD = [0, 0, 2, 15, 70, 210, 320, 280, 130, 20, 0, 0]

# "True" site behaviour used to generate the data (kWh per day)
BASE_KWH_PER_DAY = 2000.0
HDD_COEF = 9.0      # kWh per HDD (fans, electric reheat)
CDD_COEF = 45.0     # kWh per CDD (chillers / RTUs)
POST_BASE_CUT = 0.12  # lighting retrofit: 12% lower base load
POST_CDD_CUT = 0.08   # HVAC controls: 8% lower cooling slope
NOISE_SD = 0.02       # 2% month-to-month noise


def _degree_days(rng: np.random.Generator, months: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    m = months.month - 1
    hdd = np.array(NORMAL_HDD, dtype=float)[m] * rng.normal(1.0, 0.10, len(months))
    cdd = np.array(NORMAL_CDD, dtype=float)[m] * rng.normal(1.0, 0.15, len(months))
    return np.clip(hdd, 0, None).round(0), np.clip(cdd, 0, None).round(0)


def monthly_billing(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base_months = pd.date_range("2024-01-01", periods=12, freq="MS")
    post_months = pd.date_range("2025-02-01", periods=12, freq="MS")
    rows = []
    for period, months in (("baseline", base_months), ("reporting", post_months)):
        hdd, cdd = _degree_days(rng, months)
        days = months.days_in_month.to_numpy()
        base = BASE_KWH_PER_DAY * (1 - POST_BASE_CUT if period == "reporting" else 1)
        ccoef = CDD_COEF * (1 - POST_CDD_CUT if period == "reporting" else 1)
        kwh = (base * days + HDD_COEF * hdd + ccoef * cdd) * rng.normal(1.0, NOISE_SD, len(months))
        for i, mth in enumerate(months):
            rows.append({"month": mth, "period": period, "days": int(days[i]),
                         "hdd": hdd[i], "cdd": cdd[i], "kwh": round(float(kwh[i]), 0)})
    return pd.DataFrame(rows)


def _daily_kw_shape(n: int, rng: np.random.Generator, start: str) -> pd.DataFrame:
    ts = pd.date_range(start, periods=n, freq="15min")
    hour = np.asarray(ts.hour + ts.minute / 60)
    weekday = np.asarray(ts.dayofweek < 5)
    occupied = weekday & (hour >= 7) & (hour < 19)
    ramp = np.where(occupied, 1.0, 0.0)
    kw = 120 + 300 * ramp * (0.85 + 0.15 * np.clip(np.sin(np.pi * (np.asarray(hour) - 7) / 12), 0, 1))
    kw = kw * rng.normal(1.0, 0.04, n)
    return pd.DataFrame({"timestamp": ts, "kw": kw})


def interval_week(seed: int = SEED, bank_step_kvar: float = 50.0, bank_steps: int = 6,
                  target_pf: float = 0.95) -> pd.DataFrame:
    """One week before and one week after the capacitor bank (15-min data).

    Before: lagging displacement PF around 0.78 at full load (motors, RTU compressors).
    After: the same kind of load, plus the lighting retrofit (lower kW) and an automatic
    capacitor bank that switches 50 kVAR stages on until the PF reaches the target.
    """
    rng = np.random.default_rng(seed + 1)
    n = 7 * 96
    pre = _daily_kw_shape(n, rng, "2024-07-08 00:00")
    post = _daily_kw_shape(n, rng, "2025-07-07 00:00")
    post["kw"] = post["kw"] * (1 - 0.10)  # retrofit lowers kW by about 10%
    for df in (pre, post):
        load_frac = (df["kw"] - 100) / 330
        pf_uncorrected = 0.74 + 0.06 * load_frac.clip(0, 1)
        df["kvar_load"] = df["kw"] * np.tan(np.arccos(pf_uncorrected)) * rng.normal(1.0, 0.03, n)
    pre["kvar"] = pre["kvar_load"]
    target_kvar = post["kw"] * np.tan(np.arccos(target_pf))
    steps = np.floor((post["kvar_load"] - target_kvar).clip(lower=0) / bank_step_kvar).clip(upper=bank_steps)
    post["kvar"] = post["kvar_load"] - steps * bank_step_kvar
    pre["period"], post["period"] = "before", "after"
    out = pd.concat([pre, post], ignore_index=True).drop(columns="kvar_load")
    # three missing meter reads in the "after" week, to exercise the data check
    gaps = out.index[out["period"] == "after"][[100, 101, 400]]
    out.loc[gaps, ["kw", "kvar"]] = np.nan
    return out
