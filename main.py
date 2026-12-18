"""Run the full true-up on simulated data and write the HTML report + CSV outputs.

Usage: python main.py --out report.html --csv-dir outputs
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from trueup import mv, power, simulate
from trueup.report import build_html


def run(out: Path, csv_dir: Path) -> dict:
    billing = simulate.monthly_billing()
    model = mv.fit_baseline(billing[billing["period"] == "baseline"])
    rep = billing[billing["period"] == "reporting"]
    sav = mv.savings_summary(model, rep)
    iv_raw = simulate.interval_week()
    check = power.data_check(iv_raw)
    iv = power.fill_gaps(iv_raw)
    before = power.period_metrics(iv[iv["period"] == "before"])
    after = power.period_metrics(iv[iv["period"] == "after"])
    demand = power.example_demand_saving(before, after)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_html(billing, model, sav, check, before, after, demand, iv), encoding="utf-8")
    csv_dir.mkdir(parents=True, exist_ok=True)
    b = billing.copy()
    b.loc[b["period"] == "reporting", "adjusted_baseline_kwh"] = sav["monthly_adjusted_baseline"].round(0)
    b.to_csv(csv_dir / "monthly_trueup.csv", index=False)
    iv.to_csv(csv_dir / "interval_15min.csv", index=False)
    summary = {
        "model": {"coef": model.coef.round(4).tolist(), "r2": model.r2, "cv_rmse_pct": model.cv_rmse, "nmbe_pct": model.nmbe},
        "savings": {k: float(v) for k, v in sav.items() if not k.startswith("monthly")},
        "before": before, "after": after, "example_demand": demand, "data_check": check,
    }
    (csv_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("outputs/Energy_savings_trueup_sample.html"))
    ap.add_argument("--csv-dir", type=Path, default=Path("outputs"))
    a = ap.parse_args()
    s = run(a.out, a.csv_dir)
    print(f"avoided kWh {s['savings']['avoided_kwh']:,.0f} +/- {s['savings']['ci_half_width_kwh']:,.0f} (90%); "
          f"PF {s['before']['pf_at_peak_kw']:.2f} -> {s['after']['pf_at_peak_kw']:.2f}; wrote {a.out}")
