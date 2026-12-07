# Power BI dashboard (optional add-on)

This folder holds an import-ready data package for a Power BI dashboard, built on top of
the same cleaned data and model used in the rest of this repo (`data/clean/`,
`src/mdr_model.py`). Power BI Desktop is a Windows GUI application with no reliable
scriptable file format, so this was **not** auto-generated as a `.pbix` — follow the steps
below in Power BI Desktop (free download: powerbi.microsoft.com/desktop) to build it.
Regenerate the data at any time with `python src/export_powerbi.py`.

## 1. Load the data

1. Open Power BI Desktop -> **Get Data** -> **Excel workbook** -> select
   `powerbi/upi_mdr_powerbi_data.xlsx`.
2. In the Navigator, tick all 5 sheets and click **Load** (not Transform — the data is
   already clean):
   - `upi_monthly` — month, volume_mn, value_cr, banks_live, is_provisional
   - `upi_p2p_p2m` — month, type (P2P/P2M), volume_mn, value_cr, is_provisional
   - `upi_ticket_size` — single sourced snapshot (see `docs/data_issues.md`)
   - `mdr_sizing` — one row per scenario (low/base/high) with revenue, GST, and each
     scenario's share of P2M total (`volume_share_of_p2m_pct`, `value_share_of_p2m_pct`)
   - `switching_scenarios` — one row per switch rate (0%/10%/30%/53%)
3. In **Model view**, draw a relationship from `upi_monthly[month]` to
   `upi_p2p_p2m[month]` (one-to-many). The other three tables don't need relationships —
   they're small, self-contained scenario tables.

## 2. Measures (Modeling -> New measure)

```DAX
Avg Ticket Size (Rs) = DIVIDE(SUM(upi_monthly[value_cr]) * 10, SUM(upi_monthly[volume_mn]))

P2M Volume Share % =
DIVIDE(
    CALCULATE(SUM(upi_p2p_p2m[volume_mn]), upi_p2p_p2m[type] = "P2M"),
    SUM(upi_p2p_p2m[volume_mn])
) * 100

P2M Value Share % =
DIVIDE(
    CALCULATE(SUM(upi_p2p_p2m[value_cr]), upi_p2p_p2m[type] = "P2M"),
    SUM(upi_p2p_p2m[value_cr])
) * 100

Operating Cost (Rs cr) = 20700
```

## 3. Pages and visuals (mirrors `outputs/charts/*.png`)

**Page 1 — UPI Growth**
- Line chart: X = `upi_monthly[month]`, Y = `upi_monthly[volume_mn]`.
- Add `[Avg Ticket Size (Rs)]` as a second line on a secondary axis (Format -> Y-axis ->
  add series, set to secondary axis).
- Title: "UPI volume keeps growing while the average ticket size shrinks".

**Page 2 — P2P vs P2M**
- Line chart: X = `upi_monthly[month]` (via the relationship), Y = `[P2M Volume Share %]`
  and `[P2M Value Share %]` as two measures on the same axis (0-100%).
- Title: "Merchant payments (P2M) lead on volume but not on value".

**Page 3 — MDR segment (headline)**
- Clustered bar chart: X = `mdr_sizing[scenario]` (low/base/high), Y = both
  `mdr_sizing[volume_share_of_p2m_pct]` and `mdr_sizing[value_share_of_p2m_pct]`.
- This shows the sensitivity range directly — a step up from the static PNG, which only
  shows the base case.
- Title: "The MDR hits a small slice of transactions but a bigger slice of value".

**Page 4 — Switching scenarios**
- Bar chart: X = `switching_scenarios[switch_rate_pct]`,
  Y = `switching_scenarios[annual_mdr_revenue_left_cr]`.
- Add a constant reference line at `[Operating Cost (Rs cr)]` (Format pane -> Analytics ->
  Constant line, or plot it as a second measure).
- Title: "More switching means less revenue — the fee could partly defeat itself".

**Optional KPI card row** (top of page 1): base-case `total_annual_revenue_cr` and
`share_of_operating_cost_pct` from `mdr_sizing` (filter to `scenario = "base"`).

## 4. Publish for the resume link

1. **Home -> Publish** -> sign in / pick a workspace -> publish.
2. In the Power BI Service, open the report -> **File -> Publish to web** (or **Share** for
   a workspace link if you don't want it fully public).
3. Copy the link — this is all public NPCI statistics and model assumptions already in this
   public GitHub repo, so there's nothing sensitive in making it public.
4. Add the link to the README's resume bullet / interview prep section.

## Notes

- `upi_ticket_size` is a single sourced data point, not a monthly series — see
  `docs/data_issues.md`. Don't chart it as a time trend.
- `mdr_sizing` and `switching_scenarios` are static scenario tables (3 and 4 rows), not
  time series — Power BI will try to auto-detect a date hierarchy on any column that looks
  date-like; if `month` in `upi_monthly`/`upi_p2p_p2m` gets auto-converted to a date
  hierarchy you don't want, right-click the field -> **remove date hierarchy** for cleaner
  month-by-month axes matching the PNG charts.
