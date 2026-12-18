"""Power factor, kVA and kVAR results from 15-minute interval data, plus an EXAMPLE tariff."""
from __future__ import annotations

import numpy as np
import pandas as pd


def data_check(df: pd.DataFrame) -> dict:
    out = {}
    for period, g in df.groupby("period", sort=False):
        out[period] = {
            "records": int(len(g)),
            "expected": 7 * 96,
            "missing": int(g["kw"].isna().sum()),
            "duplicate_timestamps": int(g["timestamp"].duplicated().sum()),
            "negative_kw": int((g["kw"] < 0).sum()),
        }
    return out


def fill_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """Linear interpolation of short gaps within each period."""
    parts = []
    for _, g in df.groupby("period", sort=False):
        g = g.copy()
        g[["kw", "kvar"]] = g[["kw", "kvar"]].interpolate(limit=4, limit_direction="both")
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def kva(kw, kvar):
    return np.sqrt(np.asarray(kw) ** 2 + np.asarray(kvar) ** 2)


def power_factor(kw, kvar):
    return np.asarray(kw) / kva(kw, kvar)


def period_metrics(g: pd.DataFrame) -> dict:
    kw, kvar = g["kw"].to_numpy(float), g["kvar"].to_numpy(float)
    s = kva(kw, kvar)
    i_peak = int(np.argmax(kw))
    kwh, kvarh = kw.sum() * 0.25, kvar.sum() * 0.25
    return {
        "kwh_week": float(kwh),
        "kvarh_week": float(kvarh),
        "avg_kw": float(kw.mean()),
        "avg_kvar": float(kvar.mean()),
        "peak_kw": float(kw[i_peak]),
        "peak_kva": float(s.max()),
        "pf_at_peak_kw": float(kw[i_peak] / s[i_peak]),
        "pf_energy_weighted": float(kwh / np.hypot(kwh, kvarh)),
        "pf_min": float((kw / s).min()),
    }


def billed_demand(peak_kw: float, pf: float, pf_threshold: float = 0.90) -> float:
    """EXAMPLE power-factor clause: billed kW = peak kW x (0.90 / PF) when PF is below 0.90."""
    return peak_kw * (pf_threshold / pf) if pf < pf_threshold else peak_kw


def example_demand_saving(before: dict, after: dict, rate_per_kw: float = 15.0) -> dict:
    b = billed_demand(before["peak_kw"], before["pf_at_peak_kw"])
    a = billed_demand(after["peak_kw"], after["pf_at_peak_kw"])
    pf_only = billed_demand(before["peak_kw"], before["pf_at_peak_kw"]) - before["peak_kw"]
    return {
        "billed_kw_before": b,
        "billed_kw_after": a,
        "monthly_saving_usd": (b - a) * rate_per_kw,
        "pf_penalty_kw_removed": pf_only,
        "pf_penalty_usd_removed": pf_only * rate_per_kw,
        "rate_per_kw": rate_per_kw,
    }


def split_kvar_reduction(before: dict, after: dict) -> dict:
    """Split the drop in average kVAR into a load-reduction part and a capacitor part.

    Without correction, kVAR tends to scale with kW. The before-period kVAR/kW ratio applied
    to the after-period kW estimates the kVAR the site would have drawn with no capacitor bank.
    """
    ratio = before["avg_kvar"] / before["avg_kw"]
    no_cap = after["avg_kw"] * ratio
    return {
        "total": before["avg_kvar"] - after["avg_kvar"],
        "from_lower_load": before["avg_kvar"] - no_cap,
        "from_capacitor": no_cap - after["avg_kvar"],
        "kvar_without_capacitor": no_cap,
    }
