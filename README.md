# Who pays for "free" UPI?

Can India's proposed 0.4% UPI merchant fee (MDR) cover the cost of running merchant payments?

**Status (December 2026):** the fee was due on 15 October 2026 and was
[postponed](https://www.medianama.com/2026/10/223-npci-delays-upi-mdr-festive-season/). It
has not started. Every revenue figure here is an estimate of what it *would* raise.

## Answer

- **4% of merchant payments carry 67% of merchant payment value.** These are the payments
  above ₹2,000: about 61 crore payments worth ₹5.94 lakh crore in September 2026.
- **The fee would cover about 71% of the cost** in the base case: about ₹14,700 crore a year
  against an estimated ₹20,700 crore (range ₹10,700–18,400 crore, or 52%–89%).
- **Break-even could take about 1.8 years** of growth in the base case, or 3.6 years if cost
  also rises 10% a year.

The share of payments that would pay the full fee is **assumed**, not measured.

## The fee

For merchant payments above ₹2,000, as
[reported from NPCI's FAQ](https://www.scconline.com/blog/post/2026/09/16/npci-released-upi-mdr-faqs-explained/):

| Business or payment | Fee |
|---|---|
| Most merchants | 0.4%, at most ₹300 |
| Railways, telecom, insurance, fuel and other notified categories | Flat ₹5 |
| Mutual funds, stockbrokers, investment platforms | 0.02%, at most ₹300 |
| Education | Reduced or capped rate |
| Small merchants receiving up to ₹1 lakh a month by UPI QR | Nothing |
| Payments of ₹2,000 or less, and personal transfers | Nothing |

Customers are not meant to pay it.

## Dashboard (Power BI)

### How big is UPI?

![UPI payments per month](outputs/dashboard/1_payments_per_month.png)

![UPI value per month](outputs/dashboard/2_value_per_month.png)

Personal (P2P) and merchant (P2M) payments:

![Personal vs merchant payments](outputs/dashboard/3_p2p_vs_p2m.png)

### Who is affected?

![Share of merchant payments by size, count](outputs/dashboard/4_count_by_size.png)

![Share of merchant payments by size, value](outputs/dashboard/5_value_by_size.png)

### Can the fee cover the cost?

Estimated at September 2026 volumes, in ₹ crore a year:

![Fee revenue vs cost](outputs/dashboard/6_revenue_vs_cost.png)

![Cost covered and years to break even](outputs/dashboard/7_break_even_table.png)

## Method

1. **Collect:** monthly UPI totals (April 2024 – October 2026) and merchant categories from
   [NPCI](https://www.npci.org.in/product/ecosystem-statistics/upi); payment-size figures for
   August and September 2026 from the free preview of
   [Dataful 24392](https://dataful.in/datasets/24392/); 2024 payment counts from the
   [RBI Payment Systems Report](https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/PSR270120251BEE95CF47F2426B9740075D405FA070.PDF).
2. **Clean and check:** the payment-size figures match NPCI's merchant totals within 1%.
3. **Model:** `src/questions_1_to_4.py` estimates revenue and break-even.
4. **Visualise:** Power BI.

Assumptions are listed in [docs/assumptions.md](docs/assumptions.md), and a one-page version
of the findings is in [docs/summary.md](docs/summary.md).

## Limitations

- **Who pays the full fee is the main unknown.** 40% / 53% / 65% of value above ₹2,000 is used.
  The base is roughly one
  [independent estimate](https://thurro.com/the-upi-mdr-pool-is-about-%E2%82%B91000-crore-a-month-and-two-thirds-of-it-sits-where-nobody-can-see-it/);
  low and high are judgement. About 75% would be needed to cover the cost today.
- **Merchant categories cannot settle it.** 45% of merchant value is "Others", the table has no
  payment-size split, and its month is unconfirmed (NPCI's month selector did not change the figures).
- **Flat ₹5 and 0.02% fees are left out** of the revenue estimate.
- **₹20,700 crore is an estimate** of industry spending on merchant payments,
  [not an audited cost](https://www.millenniumpost.in/business/upi-fee-why-govt-is-putting-a-price-on-big-merchant-payments-676217).
- **Break-even is a simple growth calculation**, not a forecast. It uses 21% yearly growth in the
  number of large merchant payments and assumes nobody avoids the fee.
- **This is not a profit estimate.** The fee is shared among banks and payment apps, and their
  costs are not known.

## How to run

```bash
pip install -r requirements.txt
python src/clean.py               # raw NPCI JSON -> monthly CSVs
python src/questions_1_to_4.py    # -> outputs/questions_1_to_4.xlsx
python src/export_powerbi.py      # -> powerbi/upi_mdr_powerbi_data.xlsx
```

To rebuild the dashboard, load **only** `powerbi/upi_mdr_powerbi_data.xlsx` into Power BI and
follow [powerbi/README.md](powerbi/README.md).

## Notes: still to do

**Dashboard**
- [ ] Add a donut of merchant value by fee type, and a category table
- [ ] Add the chart of revenue if some payments avoid the fee
- [ ] Add a text note on the revenue page that the fee is postponed
- [ ] Replace column names such as `cost_cr` with plain labels
- [ ] Save the `.pbix` file to `powerbi/`

**Analysis**
- [ ] Get more months of payment-size data
- [ ] Confirm the fee rules against NPCI's own FAQ
- [ ] Compare the fee with merchants' profit margins by business type
- [ ] Compare before and after once the fee starts

## Earlier version

The first version assumed the payment-size shares before the data above was found, and its
revenue and switching figures should not be used. It remains in `src/mdr_model.py`,
`src/charts.py`, `sql/analysis.sql`, `notebooks/`, `outputs/charts/` and
`outputs/scenarios.xlsx`.
