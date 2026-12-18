> **Proprietary - All Rights Reserved.** Licensed to Sandeep Grover. No reuse, copying, modification, or distribution without prior written permission. See LICENSE.

# Energy Savings True-Up

An IPMVP-aligned statistical savings analysis, shown end to end on **simulated** data for one commercial site:
a lighting and HVAC controls retrofit plus an automatic capacitor bank.

What it computes:

- **Weather-adjusted energy savings (avoided energy)**: a degree-day baseline model (kWh/day ~ HDD/day + CDD/day, base 65 F) fitted on
  12 baseline months, driven by reporting-period weather to give the adjusted baseline; avoided energy = adjusted
  baseline - actual use (IPMVP Option C, whole facility).
- **Model quality**: R-squared, CV(RMSE) and NMBE as defined in ASHRAE Guideline 14.
- **Savings uncertainty**: OLS prediction interval for the 12-month total (90% confidence), cross-checked with the
  Guideline 14 fractional savings uncertainty approximation.
- **Power quality from 15-minute kW/kVAR data**: kVA = sqrt(kW^2 + kVAR^2), PF = kW/kVA, peak kW and kVA,
  kVARh, lowest interval PF, before vs after, with the kVAR drop split into a capacitor part and a
  lower-load part.
- **Bill impact under an EXAMPLE tariff** ($0.11/kWh, $15/kW-month, billed kW raised by 0.90/PF below PF 0.90).
  A real study uses the site's own rate schedule.
- A data check (completeness, duplicates, negative values, short-gap interpolation).

References: IPMVP (EVO); FEMP M&V Guidelines: Measurement and Verification for Performance-Based Contracts,
version 5.0 (US DOE, 2024); ASHRAE Guideline 14, Measurement of Energy, Demand, and Water Savings; NREL Uniform
Methods Project (whole-building retrofit with consumption data analysis protocol).

This is a statistical analysis. Where a report must be signed by a PE or CMVP, it is prepared so the
engineer of record can review and sign it.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py --out outputs/Energy_savings_trueup_sample.html --csv-dir outputs
pytest -q
```

## Layout

- `trueup/simulate.py` - simulated monthly bills with degree-days and two weeks of 15-minute kW/kVAR data
- `trueup/mv.py` - baseline regression, fit statistics, adjusted baseline, avoided energy and uncertainty
- `trueup/power.py` - data check, gap fill, kVA, PF, kVAR metrics and the example demand clause
- `trueup/report.py` - dark-theme HTML report; every number is injected from the computed results
- `tests/` - pytest checks (known-coefficient recovery, fit statistics, interval coverage, PF math, report build)
