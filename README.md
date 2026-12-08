# Who pays for "free" UPI?

Sizing the impact of India's 0.4% UPI merchant fee (MDR), proposed for 15 Oct 2026 and since postponed.

> **Update, December 2026:** the fee was postponed and has not started; no official date has
> been announced. The payment-size shares and revenue figures below are superseded by
> `src/questions_1_to_4.py`.

## Question

NPCI had planned that from 15 October 2026 it would charge a **0.4% merchant fee (MDR)** on person-to-merchant
(P2M) UPI payments above ₹2,000, capped at ₹300 per transaction — ending six years of zero
MDR on UPI. This is **not a tax on UPI and customers pay nothing**: it's a fee charged to
merchants, and P2P transfers plus small merchants receiving up to ₹1 lakh/month via UPI QR
stay exempt. The new fee applies to only a small share of UPI transactions. Is that share
big enough to fund the system (UPI's estimated ₹20,700 crore/year operating cost), and is it
big enough to push merchants and customers away from UPI?

## Key findings

- **Merchant payments above ₹2,000 are a small slice of transactions but a much bigger
  slice of value.** Under this project's base-case assumption (NPCI does not publish a
  monthly ticket-size series — see Limitations), payments above ₹2,000 are an estimated
  **~10% of P2M transaction volume but ~35% of P2M value** (Jul–Sep 2026 average).
- **The MDR could raise roughly ₹13,600 crore a year in the base case** (range **₹8,650 –
  18,630 crore**, low/base/high assumptions) — covering **~66%** of UPI's ₹20,700 crore
  annual operating cost in the base case (range **42% – 90%**).
- **If customers or merchants switch away, revenue drops faster than the switching rate
  itself would suggest**, because the fee only applies to the segment that's switching: at
  the LocalCircles survey's 53% stated-intent ceiling, annual revenue falls to an estimated
  **₹6,390 crore (~31% of the operating cost)** — down from ₹13,600 crore at 0% switching.
  The fee could partly defeat itself.

## Charts

**1. UPI keeps growing while the average ticket size shrinks**
![UPI growth](outputs/charts/01_upi_growth.png)

**2. P2M leads on transaction count, P2P leads on rupee value**
![P2P vs P2M](outputs/charts/02_p2p_vs_p2m.png)

**3. The MDR-affected segment: small share of transactions, bigger share of value (headline chart)**
![MDR segment](outputs/charts/03_mdr_segment.png)

**4. More switching, less revenue — the fee could partly defeat itself**
![Scenarios](outputs/charts/04_scenarios.png)

## Method

- **Data**: NPCI UPI Ecosystem & Product Statistics, April 2024 – October 2026 (31 months),
  collected from NPCI's own JSON endpoints via a browser session (plain scripted requests are
  blocked — see `docs/data_issues.md`).
- **Cleaning**: `src/clean.py` builds tidy monthly CSVs in `data/clean/`, reconciling P2P +
  P2M volume against NPCI's reported total for every month (all within 1%).
- **SQL**: `sql/analysis.sql` — 8 queries in DuckDB covering monthly trend, MoM/YoY growth
  (`LAG()`), rolling averages, P2P/P2M share, ticket-size mix, the MDR segment base, record
  months (`RANK()`), and an early before/after check.
- **Model**: `src/mdr_model.py` sizes the MDR-eligible P2M segment and annual revenue under
  low/base/high assumptions, then models 0%/10%/30%/53% switching scenarios.
- **Tools**: Python, pandas, DuckDB, Matplotlib, Jupyter, openpyxl.

## Assumptions and limitations

- **NPCI does not publish a monthly transaction-value-bucket (ticket-size) series.** The
  share of P2M value/volume above ₹2,000, the share going to exempt small merchants, the
  share in flat-₹5 categories, and the revenue lost to the ₹300 cap are therefore all
  **low/base/high assumptions**, not measured figures — every one is documented with its
  reasoning in `docs/assumptions.md`. Treat all revenue figures as a *range*, not a precise
  number.
- **The 53% switching figure is a stated-intent survey ceiling (LocalCircles/Inc42), not a
  behavioural forecast.** Real switching is very likely lower; it's used here as an explicit
  upper bound, not a prediction.
- **There is no post-fee data.** The MDR was postponed before its 15 Oct 2026 start date.
  The latest month in this build is Oct 2026, which is provisional.
- **Data is aggregated at the national, monthly level** — this can show correlation (e.g.
  P2M volume growth) but can't show the effect of a fee that has not started, and can't
  distinguish exempt small merchants from larger ones within the P2M total.
- 18% GST on the MDR is modelled on top of NPCI's own revenue to show the merchant's total
  cost; GST-registered merchants can recover it as input tax credit, so it's a pass-through
  cost for them, not shown as part of NPCI's ₹13,600 crore estimate.

## How to run

```bash
pip install -r requirements.txt
python src/collect.py      # documents the NPCI data collection (raw files already in data/raw/)
python src/clean.py        # data/raw/ -> tidy CSVs in data/clean/
python src/mdr_model.py    # sizing + scenarios -> outputs/scenarios.xlsx
python src/charts.py       # -> outputs/charts/*.png
jupyter nbconvert --to notebook --execute --inplace notebooks/upi_mdr_analysis.ipynb
```

## Optional: Power BI dashboard

In Power BI Desktop, load **only** `powerbi/upi_mdr_powerbi_data.xlsx` (Get data > Excel
workbook, tick all six sheets, Load). Follow `powerbi/README.md` to build the three pages.
Regenerate the file with `python src/export_powerbi.py`.

## Next steps

- Secondary analysis (P2P vs P2M trend, ticket-size trend, before/after check) is partly
  covered in `sql/analysis.sql` (queries 4, 1, 8) but limited by the ticket-size data gap.
- With transaction-level data (not just aggregated monthly totals), the next step would be
  comparing MDR-affected and exempt merchants' UPI usage before and after the fee starts,
  rather than inferring it from assumption ranges.
- RBI Payment System Indicators and PhonePe Pulse (state/district detail) were left out to
  keep this build inside its ~2-hour scope — both are optional extensions.
