"""Baseline model, fit statistics and avoided energy (IPMVP Option C style, whole-facility)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class BaselineModel:
    coef: np.ndarray          # [intercept kWh/day, kWh per HDD, kWh per CDD]
    cov: np.ndarray           # parameter covariance (per-day units)
    sigma: float              # residual SD of average daily kWh
    n: int
    p: int
    r2: float
    cv_rmse: float            # percent, ASHRAE Guideline 14 definition (n - p)
    nmbe: float               # percent, ASHRAE Guideline 14 definition (n - p)


def _design(df: pd.DataFrame) -> np.ndarray:
    d = df["days"].to_numpy(float)
    return np.column_stack([np.ones(len(df)), df["hdd"].to_numpy(float) / d, df["cdd"].to_numpy(float) / d])


def fit_baseline(baseline: pd.DataFrame) -> BaselineModel:
    """OLS of average daily kWh on average daily HDD and CDD (degree-days per day)."""
    X = _design(baseline)
    y = baseline["kwh"].to_numpy(float) / baseline["days"].to_numpy(float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    n, p = X.shape
    sigma2 = float(resid @ resid) / (n - p)
    cov = sigma2 * np.linalg.inv(X.T @ X)
    # fit statistics on monthly kWh (the billed quantity)
    days = baseline["days"].to_numpy(float)
    y_m, r_m = y * days, resid * days
    cv = np.sqrt((r_m @ r_m) / (n - p)) / y_m.mean() * 100
    nmbe = r_m.sum() / ((n - p) * y_m.mean()) * 100
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    return BaselineModel(coef, cov, float(np.sqrt(sigma2)), n, p, float(r2), float(cv), float(nmbe))


def adjusted_baseline(model: BaselineModel, reporting: pd.DataFrame) -> np.ndarray:
    """Baseline kWh the site would have used under reporting-period weather."""
    return (_design(reporting) @ model.coef) * reporting["days"].to_numpy(float)


def savings_summary(model: BaselineModel, reporting: pd.DataFrame, confidence: float = 0.90) -> dict:
    adj = adjusted_baseline(model, reporting)
    actual = reporting["kwh"].to_numpy(float)
    avoided = float((adj - actual).sum())
    days = reporting["days"].to_numpy(float)
    # Exact OLS prediction variance for the 12-month total of baseline consumption:
    # parameter uncertainty (a' Cov a) + month-level residual scatter (sigma^2 * sum days^2)
    a = (_design(reporting) * days[:, None]).sum(axis=0)
    var_total = float(a @ model.cov @ a) + model.sigma ** 2 * float((days ** 2).sum())
    t = stats.t.ppf(0.5 + confidence / 2, model.n - model.p)
    half_width = float(t * np.sqrt(var_total))
    # ASHRAE Guideline 14 fractional savings uncertainty approximation (monthly data, 1.26 factor)
    m = len(reporting)
    frac = avoided / adj.sum()
    fsu = t * 1.26 * (model.cv_rmse / 100) * np.sqrt((model.n / m) * (1 + 2 / model.n) / m) / frac
    return {
        "adjusted_baseline_kwh": float(adj.sum()),
        "actual_kwh": float(actual.sum()),
        "avoided_kwh": avoided,
        "savings_pct": frac * 100,
        "confidence": confidence,
        "ci_half_width_kwh": half_width,
        "ci_low_kwh": avoided - half_width,
        "ci_high_kwh": avoided + half_width,
        "relative_precision_pct": half_width / avoided * 100,
        "g14_fsu_pct": float(fsu * 100),
        "monthly_adjusted_baseline": adj,
        "monthly_actual": actual,
    }
