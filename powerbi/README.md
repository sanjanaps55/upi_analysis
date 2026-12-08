# Power BI dashboard

## Which file to load

**Load only this one file:**

```
C:\visual codes\Projects\upi_payments\powerbi\upi_mdr_powerbi_data.xlsx
```

It already contains all the data the dashboard needs. Do **not** load the CSV files in
`data/`, the JSON or PDF files in `data/raw/`, or the Excel files in `outputs/`.

## How to load it

1. Open **Power BI Desktop**.
2. On the **Home** tab, click **Get data**, then **Excel workbook**.
3. Paste the path above into the **File name** box and click **Open**.
4. In the **Navigator** window, tick all six sheets listed below.
5. Click **Load**.

You should now see six tables in the **Data** pane on the right. No relationships between
tables are needed. If Power BI creates some automatically, delete them in **Model view**.

| Sheet to tick | One row is |
|---|---|
| `upi_monthly` | a month of all UPI (volume in millions, value in Rs crore) |
| `p2p_p2m` | a month of personal (P2P) or merchant (P2M) payments |
| `merchant_size` | a month and size band of merchant payments (Aug and Sep 2026 only) |
| `merchant_categories` | a business category, with its fee type (month unconfirmed) |
| `revenue_scenarios` | low, base or high case |
| `avoidance_scenarios` | a share of payments avoiding the fee |

The fee has been postponed, so label all revenue as "if the fee applied at Sep 2026 volumes".

If the data changes, run `python src/export_powerbi.py` from the project folder, then click
**Refresh** in Power BI. Close the Excel file before running the script.

## Page 1: How big is UPI?

| Visual | Fields |
|---|---|
| Line chart | X `upi_monthly[month]`, Y `volume_mn` |
| Line chart | X `upi_monthly[month]`, Y `value_cr` |
| Stacked column | X `p2p_p2m[month]`, Y `volume_mn`, Legend `type` |

## Page 2: Who is affected?

| Visual | Fields |
|---|---|
| 100% stacked bar (count) | Y `merchant_size[month]`, X `volume_mn`, Legend `band` |
| 100% stacked bar (value) | Y `merchant_size[month]`, X `value_cr`, Legend `band` |
| Donut | Legend `merchant_categories[fee_group]`, Values `value_cr` |
| Table | `description`, `fee_group`, `value_cr`, `average_payment_rupees` |

Note on the page: categories cover all payment sizes, not just payments above Rs 2,000.

## Page 3: Can the fee cover the cost?

| Visual | Fields |
|---|---|
| Clustered column | X `revenue_scenarios[scenario]`, Y `annual_revenue_cr` and `cost_cr` |
| Table | `scenario`, `full_fee_share`, `cost_covered_pct`, both break-even columns |
| Clustered column | X `avoidance_scenarios[avoided_pct]`, Y `annual_revenue_cr` and `cost_cr` |

Note on the page: `full_fee_share` is an assumption, and Rs 20,700 crore is an estimate.

If Power BI turns a month into a year/quarter hierarchy, click the arrow on the axis field
and pick `month` instead of **Date Hierarchy**.

## Sources

- NPCI UPI statistics: https://www.npci.org.in/product/ecosystem-statistics/upi
- Payment sizes: https://dataful.in/datasets/24392/ (free preview rows)
- Growth since 2024, RBI Payment Systems Report, Dec 2024:
  https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/PSR270120251BEE95CF47F2426B9740075D405FA070.PDF
