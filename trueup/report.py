"""Dark-theme HTML sample report. Every number is injected from the computed results."""
from __future__ import annotations

import html

import numpy as np
import pandas as pd

ENERGY_RATE = 0.11   # EXAMPLE $/kWh
DEMAND_RATE = 15.0   # EXAMPLE $/kW-month

CSS = """
:root{--bg:#0a0a0f;--surface:#12121a;--surface2:#1a1a26;--border:#2a2a3a;--text:#e6e6f0;--muted:#9a9ab0;
--accent:#6c5ce7;--accent2:#a29bfe;--green:#00b894;--orange:#e17055;--teal:#00cec9;--yellow:#fdcb6e;--red:#ff7675}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.6 'Segoe UI',system-ui,sans-serif}
.strip{background:#e17055;color:#1a0f0a;font-weight:600;text-align:center;padding:8px 12px;font-size:14px}
.hero{background:linear-gradient(135deg,#0f1530 0%,#14204a 50%,#0d2a3a 100%);padding:48px 24px 36px}
.wrap{max-width:1040px;margin:0 auto;padding:0 24px}
.hero h1{margin:0 0 6px;font-size:34px;line-height:1.2}.hero h1 span{color:var(--accent2)}
.hero p{margin:0;color:var(--muted)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:26px}
.stat{background:rgba(255,255,255,.04);border:1px solid var(--border);border-radius:10px;padding:14px}
.stat b{display:block;font-size:24px;color:#fff}.stat small{color:var(--muted)}
.meta{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--border);border-bottom:1px solid var(--border)}
.meta div{background:var(--surface);padding:12px 16px;font-size:13px}.meta div b{display:block;color:var(--accent2);font-size:11px;text-transform:uppercase;letter-spacing:.06em}
section{margin:34px auto}
.sh{display:flex;align-items:center;gap:12px;margin-bottom:14px}.sh h2{margin:0;font-size:21px}
.num{width:36px;height:36px;border-radius:8px;background:var(--accent);display:flex;align-items:center;justify-content:center;font-weight:700;flex:none}
.card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:20px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 10px;border-bottom:1px solid var(--border);text-align:left}
th{color:var(--muted);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.04em}td.r,th.r{text-align:right}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600}
.ok{background:rgba(0,184,148,.15);color:var(--green)}.warn{background:rgba(253,203,110,.15);color:var(--yellow)}.ex{background:rgba(225,112,85,.15);color:var(--orange)}
.eq{font-family:Consolas,monospace;background:var(--surface2);padding:12px 14px;border-radius:8px;margin:0 0 14px;overflow-x:auto}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.chart{display:flex;align-items:flex-end;gap:8px;height:240px;padding:10px 4px 0;border-bottom:1px solid var(--border)}
.mo{flex:1;display:flex;align-items:flex-end;justify-content:center;gap:3px;height:100%}
.bar{width:44%;border-radius:4px 4px 0 0}.b1{background:var(--accent2)}.b2{background:var(--teal)}
.xl{display:flex;gap:8px;padding:6px 4px 0}.xl div{flex:1;text-align:center;font-size:11px;color:var(--muted)}
.legend{display:flex;gap:18px;font-size:13px;color:var(--muted);margin-top:10px}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.hbar{margin:10px 0}.hbar .lab{display:flex;justify-content:space-between;font-size:13px;color:var(--muted)}
.track{height:16px;background:var(--surface2);border-radius:8px;overflow:hidden;margin-top:4px}.fill{height:100%;border-radius:8px}
.rec{border-left:4px solid var(--green);background:var(--surface);border-radius:8px;padding:14px 16px;margin-bottom:10px}
.rec.o{border-left-color:var(--orange)}.rec.r{border-left-color:var(--red)}.rec b{display:block;margin-bottom:2px}
ul.check{list-style:none;padding:0;margin:0}ul.check li{padding:7px 0 7px 30px;position:relative;border-bottom:1px solid var(--border)}
ul.check li:before{content:'\\2713';position:absolute;left:4px;color:var(--green);font-weight:700}ul.check li.todo:before{content:'\\25CB';color:var(--yellow)}
.note{color:var(--muted);font-size:13px;margin-top:10px}
footer{border-top:1px solid var(--border);padding:26px 24px;text-align:center;color:var(--muted);font-size:13px;margin-top:40px}
footer b{color:var(--text);font-size:15px}
@media(max-width:760px){.stats,.meta{grid-template-columns:1fr 1fr}.grid2{grid-template-columns:1fr}}
"""


def _f(x, d=0):
    return f"{x:,.{d}f}"


def _pct(new: float, old: float) -> str:
    d = (new / old - 1) * 100
    return f"{abs(d):.0f}% {'more' if d >= 0 else 'fewer'}"


def _status(missing: int) -> str:
    if missing == 0:
        return '<span class="badge ok">Complete</span>'
    return f'<span class="badge warn">{missing} gaps filled (linear)</span>'


def _svg_day(before: pd.DataFrame, after: pd.DataFrame) -> str:
    """Inline SVG: kVA over one weekday (Wednesday), before vs after."""
    w, h, pad = 1000, 260, 44
    series = []
    for g in (before, after):
        day = g[g["timestamp"].dt.dayofweek == 2]
        series.append(np.hypot(day["kw"].to_numpy(), day["kvar"].to_numpy()))
    ymax = max(s.max() for s in series) * 1.08
    def pts(s):
        xs = pad + np.arange(len(s)) / (len(s) - 1) * (w - 2 * pad)
        ys = h - pad - s / ymax * (h - 2 * pad)
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    ticks = "".join(
        f'<text x="{pad + hr / 24 * (w - 2 * pad):.0f}" y="{h - 10}" fill="#9a9ab0" font-size="13" text-anchor="middle">{hr:02d}:00</text>'
        for hr in range(0, 25, 3))
    yt = "".join(
        f'<line x1="{pad}" x2="{w - pad}" y1="{h - pad - v / ymax * (h - 2 * pad):.0f}" y2="{h - pad - v / ymax * (h - 2 * pad):.0f}" stroke="#2a2a3a"/>'
        f'<text x="{pad - 4}" y="{h - pad - v / ymax * (h - 2 * pad) + 4:.0f}" fill="#9a9ab0" font-size="13" text-anchor="end">{v}</text>'
        for v in range(0, int(ymax), 200))
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="kVA on a typical weekday, before and after">'
            f'{yt}{ticks}<polyline fill="none" stroke="#e17055" stroke-width="2.2" points="{pts(series[0])}"/>'
            f'<polyline fill="none" stroke="#00cec9" stroke-width="2.2" points="{pts(series[1])}"/></svg>')


def build_html(billing: pd.DataFrame, model, sav: dict, check: dict, before: dict, after: dict,
               demand: dict, iv: pd.DataFrame) -> str:
    rep = billing[billing["period"] == "reporting"].reset_index(drop=True)
    base = billing[billing["period"] == "baseline"]
    adj, act = sav["monthly_adjusted_baseline"], sav["monthly_actual"]
    vmax = max(adj.max(), act.max())
    bars = "".join(
        f'<div class="mo"><div class="bar b1" style="height:{a / vmax * 100:.1f}%" title="Adjusted baseline {_f(a)} kWh"></div>'
        f'<div class="bar b2" style="height:{b / vmax * 100:.1f}%" title="Actual {_f(b)} kWh"></div></div>'
        for a, b in zip(adj, act))
    xl = "".join(f"<div>{m:%b %y}</div>" for m in rep["month"])
    kvar_red = (1 - after["avg_kvar"] / before["avg_kvar"]) * 100
    from trueup.power import split_kvar_reduction
    split = split_kvar_reduction(before, after)
    cap_pct = split["from_capacitor"] / split["total"] * 100
    kva_red = before["peak_kva"] - after["peak_kva"]
    energy_usd = sav["avoided_kwh"] * ENERGY_RATE
    cv_ok = model.cv_rmse < 20
    from scipy import stats as _st
    t90 = _st.t.ppf(0.95, model.n - model.p)
    t68 = _st.t.ppf(0.84, model.n - model.p)
    unc68_pct = sav["relative_precision_pct"] * t68 / t90
    chk = check
    b_iv, a_iv = iv[iv["period"] == "before"], iv[iv["period"] == "after"]

    savings_rows = [
        ("Energy (12 months, weather-adjusted avoided energy)", f"{_f(sav['adjusted_baseline_kwh'])} kWh", f"{_f(sav['actual_kwh'])} kWh",
         f"{_f(sav['avoided_kwh'])} kWh ({sav['savings_pct']:.1f}%)", f"${_f(energy_usd)}/year"),
        ("Peak demand (sample week)", f"{_f(before['peak_kw'])} kW", f"{_f(after['peak_kw'])} kW",
         f"{_f(before['peak_kw'] - after['peak_kw'])} kW", f"${_f((before['peak_kw'] - after['peak_kw']) * DEMAND_RATE)}/month (lower kW)"),
        ("Average reactive power", f"{_f(before['avg_kvar'])} kVAR", f"{_f(after['avg_kvar'])} kVAR",
         f"{_f(before['avg_kvar'] - after['avg_kvar'])} kVAR ({kvar_red:.0f}%)", "-"),
        ("Peak apparent power", f"{_f(before['peak_kva'])} kVA", f"{_f(after['peak_kva'])} kVA", f"{_f(kva_red)} kVA", "-"),
        ("Power factor at peak", f"{before['pf_at_peak_kw']:.2f}", f"{after['pf_at_peak_kw']:.2f}",
         f"+{after['pf_at_peak_kw'] - before['pf_at_peak_kw']:.2f}", f"${_f(demand['pf_penalty_usd_removed'])}/month (PF charge removed)"),
        ("Billed demand, total of the two rows above", f"{_f(demand['billed_kw_before'])} kW", f"{_f(demand['billed_kw_after'])} kW",
         f"{_f(demand['billed_kw_before'] - demand['billed_kw_after'])} kW", f"${_f(demand['monthly_saving_usd'])}/month"),
    ]
    srows = "".join(f"<tr><td>{a}</td><td class='r'>{b}</td><td class='r'>{c}</td><td class='r'>{d}</td><td class='r'>{e}</td></tr>"
                    for a, b, c, d, e in savings_rows)
    crow = "".join(
        f"<tr><td>{k.capitalize()} week</td><td class='r'>{v['records']}/{v['expected']}</td><td class='r'>{v['missing']}</td>"
        f"<td class='r'>{v['duplicate_timestamps']}</td><td class='r'>{v['negative_kw']}</td>"
        f"<td>{_status(v['missing'])}</td></tr>"
        for k, v in chk.items())
    c = model.coef
    pf_hbars = "".join(
        f'<div class="hbar"><div class="lab"><span>{lab}</span><span>{v:.2f}</span></div>'
        f'<div class="track"><div class="fill" style="width:{v * 100:.0f}%;background:{col}"></div></div></div>'
        for lab, v, col in (("Before, at peak", before["pf_at_peak_kw"], "#e17055"),
                            ("After, at peak", after["pf_at_peak_kw"], "#00cec9"),
                            ("Before, week average", before["pf_energy_weighted"], "#e17055"),
                            ("After, week average", after["pf_energy_weighted"], "#00cec9")))
    pf_hbars += (f'<p class="note">The example tariff adds a charge when PF is below 0.90. Before: {before["pf_at_peak_kw"]:.2f} at peak '
                 f'({"charged" if before["pf_at_peak_kw"] < 0.90 else "no charge"}). After: {after["pf_at_peak_kw"]:.2f} '
                 f'({"charged" if after["pf_at_peak_kw"] < 0.90 else "no charge"}), which removes '
                 f'{_f(demand["pf_penalty_kw_removed"])} billed kW per month.</p>')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Energy Savings True-Up - Sample Report</title><style>{CSS}</style></head><body>
<div class="strip">Sample output - simulated data; not a certified engineering report</div>
<div class="hero"><div class="wrap">
<h1>Energy Savings <span>True-Up Report</span></h1>
<p>One commercial site &middot; lighting and HVAC controls retrofit plus an automatic capacitor bank &middot; 12-month baseline vs 12-month reporting period</p>
<div class="stats">
<div class="stat"><b>{_f(sav['avoided_kwh'])}</b><small>kWh avoided in 12 months ({sav['savings_pct']:.1f}%)</small></div>
<div class="stat"><b>&plusmn;{_f(sav['ci_half_width_kwh'])}</b><small>kWh uncertainty, 90% confidence</small></div>
<div class="stat"><b>{before['pf_at_peak_kw']:.2f} &rarr; {after['pf_at_peak_kw']:.2f}</b><small>power factor at peak demand</small></div>
<div class="stat"><b>{kvar_red:.0f}%</b><small>less reactive power (kVAR), {cap_pct:.0f}% of it from the capacitor bank</small></div>
</div></div></div>
<div class="meta"><div><b>Tools</b>Python (pandas, NumPy, SciPy)</div><div><b>Data in</b>24 monthly bills, degree-days, 15-min kW/kVAR</div>
<div><b>Deliverable</b>True-up report + calculation workbook</div><div><b>Analyst</b>Sandeep Grover, PhD</div></div>
<div class="wrap">

<section><div class="sh"><div class="num">1</div><h2>Data check</h2></div><div class="card">
<table><tr><th>Billing data</th><th class="r">Months</th><th class="r">Total kWh</th><th class="r">HDD</th><th class="r">CDD</th><th>Status</th></tr>
<tr><td>Baseline ({base['month'].min():%b %Y} - {base['month'].max():%b %Y})</td><td class="r">{len(base)}</td><td class="r">{_f(base['kwh'].sum())}</td><td class="r">{_f(base['hdd'].sum())}</td><td class="r">{_f(base['cdd'].sum())}</td><td>{_status(12 - base['kwh'].notna().sum())}</td></tr>
<tr><td>Reporting ({rep['month'].min():%b %Y} - {rep['month'].max():%b %Y})</td><td class="r">{len(rep)}</td><td class="r">{_f(rep['kwh'].sum())}</td><td class="r">{_f(rep['hdd'].sum())}</td><td class="r">{_f(rep['cdd'].sum())}</td><td>{_status(12 - rep['kwh'].notna().sum())}</td></tr>
</table>
<table style="margin-top:14px"><tr><th>15-min interval data</th><th class="r">Records</th><th class="r">Missing</th><th class="r">Duplicates</th><th class="r">Negative kW</th><th>Status</th></tr>{crow}</table>
<p class="note">The installation month is excluded from both periods. The reporting year had {_pct(rep['hdd'].sum(), base['hdd'].sum())} heating degree-days and {_pct(rep['cdd'].sum(), base['cdd'].sum())} cooling degree-days than the baseline year, so a raw bill-to-bill comparison ({_f(base['kwh'].sum() - rep['kwh'].sum())} kWh) would misstate the weather-adjusted savings ({_f(sav['avoided_kwh'])} kWh).</p>
</div></section>

<section><div class="sh"><div class="num">2</div><h2>Baseline model and fit statistics</h2></div><div class="card">
<div class="eq">kWh/day = {c[0]:,.1f} + {c[1]:.2f} &times; HDD/day + {c[2]:.2f} &times; CDD/day &nbsp;&nbsp;(base 65&deg;F, OLS, n = {model.n})</div>
<table><tr><th>Statistic</th><th class="r">Value</th><th>Screening target</th><th>Result</th></tr>
<tr><td>R&sup2; (on average daily kWh)</td><td class="r">{model.r2:.2f}</td><td>Weather explains most of the variation</td><td><span class="badge {'ok' if model.r2 >= 0.75 else 'warn'}">{'Pass' if model.r2 >= 0.75 else 'Review'}</span></td></tr>
<tr><td>CV(RMSE), monthly</td><td class="r">{model.cv_rmse:.1f}%</td><td>Below 20% (conservative screen within ASHRAE Guideline 14 limits)</td><td><span class="badge {'ok' if cv_ok else 'warn'}">{'Pass' if cv_ok else 'Review'}</span></td></tr>
<tr><td>NMBE</td><td class="r">{model.nmbe:+.2f}%</td><td>Close to zero (internal screen: within &plusmn;0.5%)</td><td><span class="badge {'ok' if abs(model.nmbe) < 0.5 else 'warn'}">{'Pass' if abs(model.nmbe) < 0.5 else 'Review'}</span></td></tr>
<tr><td>Savings uncertainty at 68% confidence</td><td class="r">&plusmn;{unc68_pct:.1f}% of savings</td><td>Below 50% of savings (ASHRAE Guideline 14)</td><td><span class="badge {'ok' if unc68_pct < 50 else 'warn'}">{'Pass' if unc68_pct < 50 else 'Review'}</span></td></tr>
</table>
<p class="note">Uncertainty comes from the regression prediction interval for the 12-month total (parameter uncertainty plus monthly scatter). The Guideline 14 fractional savings uncertainty approximation gives &plusmn;{sav['g14_fsu_pct']:.1f}% at 90% confidence, in line with the &plusmn;{sav['relative_precision_pct']:.1f}% above.</p>
</div></section>

<section><div class="sh"><div class="num">3</div><h2>Savings summary</h2></div><div class="card">
<table><tr><th>Metric</th><th class="r">Baseline / before</th><th class="r">Reporting / after</th><th class="r">Reduction</th><th class="r">Value <span class="badge ex">example tariff</span></th></tr>{srows}</table>
<p class="note">Avoided energy, 90% confidence: {_f(sav['ci_low_kwh'])} to {_f(sav['ci_high_kwh'])} kWh. Dollar values use an EXAMPLE tariff (${ENERGY_RATE:.2f}/kWh, ${DEMAND_RATE:.0f}/kW-month, billed kW raised by 0.90/PF when PF is below 0.90). The real report uses the site's own rate schedule. Demand figures come from one summer week before and after; the full study uses every billing month.</p>
</div></section>

<section><div class="sh"><div class="num">4</div><h2>Monthly adjusted baseline vs actual use</h2></div><div class="card">
<div class="chart">{bars}</div><div class="xl">{xl}</div>
<div class="legend"><span><i style="background:#a29bfe"></i>Adjusted baseline (what the site would have used, reporting-period weather)</span><span><i style="background:#00cec9"></i>Actual metered kWh</span></div>
</div></section>

<section><div class="sh"><div class="num">5</div><h2>Power factor and kVA, before vs after (retrofit + capacitor bank)</h2></div>
<div class="grid2"><div class="card">{pf_hbars}
</div>
<div class="card"><table><tr><th>Interval result</th><th class="r">Before</th><th class="r">After</th></tr>
<tr><td>kWh in the week</td><td class="r">{_f(before['kwh_week'])}</td><td class="r">{_f(after['kwh_week'])}</td></tr>
<tr><td>kVARh in the week</td><td class="r">{_f(before['kvarh_week'])}</td><td class="r">{_f(after['kvarh_week'])}</td></tr>
<tr><td>Peak kW</td><td class="r">{_f(before['peak_kw'])}</td><td class="r">{_f(after['peak_kw'])}</td></tr>
<tr><td>Peak kVA</td><td class="r">{_f(before['peak_kva'])}</td><td class="r">{_f(after['peak_kva'])}</td></tr>
<tr><td>Lowest 15-min PF</td><td class="r">{before['pf_min']:.2f}</td><td class="r">{after['pf_min']:.2f}</td></tr></table>
<p class="note">kVA = &radic;(kW&sup2; + kVAR&sup2;), PF = kW / kVA. The lowest PF after correction occurs at light night load, when the kVAR above the 0.95 target is less than one 50 kVAR stage, so no stage switches in.</p></div></div>
<div class="card" style="margin-top:16px"><div style="font-size:13px;color:#9a9ab0;margin-bottom:6px">kVA on a typical weekday (Wednesday, 15-min intervals)</div>{_svg_day(b_iv, a_iv)}
<div class="legend"><span><i style="background:#e17055"></i>Before</span><span><i style="background:#00cec9"></i>After (retrofit + capacitor bank)</span></div></div>
<div class="rec" style="margin-top:16px"><b>Reactive power is down {kvar_red:.0f}% ({_f(split["total"])} kVAR) and peak kVA by {_f(kva_red)} kVA.</b>The retrofit lowered kW, which lowers kVAR too. Holding the before-period kVAR/kW ratio, the site would have drawn about {_f(split["kvar_without_capacitor"])} kVAR with no capacitor bank, so about {_f(split["from_capacitor"])} kVAR of the drop comes from the bank and {_f(split["from_lower_load"])} kVAR from the lower load. Under a kVA- or PF-adjusted demand tariff this is a direct bill saving; it also frees transformer and feeder capacity.</div>
<div class="rec o"><b>kWh from the capacitor bank itself is small.</b>Power factor correction mainly lowers kVAR, kVA and any PF charge. Any loss reduction on the site's own wiring is minor and is not counted as kWh savings here.</div>
</section>

<section><div class="sh"><div class="num">6</div><h2>Method</h2></div><div class="card">
<ul class="check">
<li>Savings are determined with an IPMVP-aligned approach (Option C, whole facility; Option B where a measure is metered on its own): avoided energy = adjusted baseline - reporting-period use.</li>
<li>The baseline is a degree-day regression fitted on 12 months, then driven by reporting-period weather (routine adjustment). Non-routine changes (floor area, hours, new loads) are adjusted separately.</li>
<li>Model quality and savings uncertainty follow ASHRAE Guideline 14 and the FEMP M&amp;V Guidelines (version 5.0); the NREL Uniform Methods Project protocol for whole-building consumption data analysis informs the approach.</li>
<li>kW, kVAR, kVA and power factor come from 15-minute interval data; demand savings are valued with the site's actual demand and PF clauses.</li>
</ul></div></section>

<section><div class="sh"><div class="num">7</div><h2>Data needed for your site</h2></div><div class="card">
<ul class="check">
<li class="todo">12+ months of utility bills before installation and all months since (kWh, billed kW or kVA, PF or kVARh if shown)</li>
<li class="todo">The rate schedule (energy, demand, power factor or kVA clauses)</li>
<li class="todo">15-minute kW and kVAR (or kVARh) interval data before and after, from the utility or the site meter</li>
<li class="todo">Installation date and scope of each measure (capacitor bank size and stages, lighting, HVAC, VFDs)</li>
<li class="todo">Site address or ZIP code (for NOAA weather), plus any changes in hours, occupancy or equipment</li>
<li class="todo">Any savings figure promised by the contractor, to true-up against</li>
</ul></div></section>
</div>
<footer><b>Sandeep Grover, PhD</b><br>Biostatistician and data scientist &middot; 12+ years of applied statistics &middot; Python, R, SPSS, Excel<br>Feel free to share with your team</footer>
</body></html>"""
