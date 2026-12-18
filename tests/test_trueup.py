import numpy as np
import pandas as pd
import pytest

from main import run
from trueup import mv, power, simulate


def test_kva_and_power_factor():
    assert power.kva(3.0, 4.0) == pytest.approx(5.0)
    assert power.power_factor(3.0, 4.0) == pytest.approx(0.6)


def test_regression_recovers_known_coefficients_without_noise():
    months = pd.date_range("2024-01-01", periods=12, freq="MS")
    days = months.days_in_month.to_numpy()
    hdd = np.array(simulate.NORMAL_HDD, float)
    cdd = np.array(simulate.NORMAL_CDD, float)
    kwh = 1500 * days + 4 * hdd + 30 * cdd
    df = pd.DataFrame({"days": days, "hdd": hdd, "cdd": cdd, "kwh": kwh})
    m = mv.fit_baseline(df)
    assert m.coef == pytest.approx([1500, 4, 30], rel=1e-6)
    assert m.cv_rmse == pytest.approx(0, abs=1e-6)


def test_fit_statistics_meet_screening_targets():
    b = simulate.monthly_billing()
    m = mv.fit_baseline(b[b["period"] == "baseline"])
    assert m.cv_rmse < 20
    assert abs(m.nmbe) < 0.5


def test_avoided_energy_and_interval_contain_true_savings():
    b = simulate.monthly_billing()
    base, rep = b[b["period"] == "baseline"], b[b["period"] == "reporting"]
    m = mv.fit_baseline(base)
    s = mv.savings_summary(m, rep)
    assert s["avoided_kwh"] == pytest.approx(s["adjusted_baseline_kwh"] - s["actual_kwh"])
    true_baseline = (simulate.BASE_KWH_PER_DAY * rep["days"] + simulate.HDD_COEF * rep["hdd"]
                     + simulate.CDD_COEF * rep["cdd"]).sum()
    true_post = ((1 - simulate.POST_BASE_CUT) * simulate.BASE_KWH_PER_DAY * rep["days"] + simulate.HDD_COEF * rep["hdd"]
                 + (1 - simulate.POST_CDD_CUT) * simulate.CDD_COEF * rep["cdd"]).sum()
    assert s["ci_low_kwh"] < true_baseline - true_post < s["ci_high_kwh"]


def test_billed_demand_example_clause():
    assert power.billed_demand(400, 0.80) == pytest.approx(450)
    assert power.billed_demand(400, 0.95) == pytest.approx(400)


def test_data_check_and_gap_fill():
    iv = simulate.interval_week()
    chk = power.data_check(iv)
    assert chk["before"]["missing"] == 0 and chk["after"]["missing"] == 3
    filled = power.fill_gaps(iv)
    assert filled[["kw", "kvar"]].isna().sum().sum() == 0


def test_capacitor_bank_raises_pf_and_cuts_kvar():
    iv = power.fill_gaps(simulate.interval_week())
    before = power.period_metrics(iv[iv["period"] == "before"])
    after = power.period_metrics(iv[iv["period"] == "after"])
    assert after["pf_at_peak_kw"] > 0.90 > before["pf_at_peak_kw"]
    assert after["avg_kvar"] < before["avg_kvar"]
    assert after["peak_kva"] < before["peak_kva"]


def test_report_builds_without_external_links(tmp_path):
    out = tmp_path / "r.html"
    s = run(out, tmp_path)
    text = out.read_text()
    assert "Sample output - simulated data; not a certified engineering report" in text
    assert "http" not in text
    assert f"{s['savings']['avoided_kwh']:,.0f}" in text
    assert (tmp_path / "monthly_trueup.csv").exists()


def test_kvar_split_adds_up():
    iv = power.fill_gaps(simulate.interval_week())
    before = power.period_metrics(iv[iv["period"] == "before"])
    after = power.period_metrics(iv[iv["period"] == "after"])
    sp = power.split_kvar_reduction(before, after)
    assert sp["from_capacitor"] + sp["from_lower_load"] == pytest.approx(sp["total"])
    assert sp["from_capacitor"] > 0 and sp["from_lower_load"] > 0
