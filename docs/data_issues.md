# Data issues log

## Sources used

| File | Source | URL | Retrieved |
|---|---|---|---|
| `data/raw/npci_p2p_p2m_raw.json` | NPCI UPI Ecosystem Statistics — "P2P and P2M Transactions" tab | https://www.npci.org.in/product/ecosystem-statistics/upi (JSON endpoint: `/api/ecosystem-statistics/get-statistics?product_name=UPI&tab_name=p2p-and-p2m-transactions`) | 2026-11-08 |
| `data/raw/npci_monthly_banks_raw.json` | NPCI UPI Product Statistics — "Monthly Statistics" tab | https://www.npci.org.in/product/upi/product-statistics (JSON endpoint: `/api/product-statistic/tab/detail?tab_name=product-statistics-upi&excel_type=monthly`) | 2026-11-08 |

Both are the JSON data NPCI's own site fetches to render its tables — captured by inspecting
network requests in a real browser session, then saved verbatim to `data/raw/`. A plain
scripted HTTP request to the same endpoints (no browser) returns `403 Forbidden` — confirmed
with `src/collect.py`, which documents the attempt. This matches the build guide's expectation
that "NPCI pages may block automated downloads."

Scope collected: April 2024 – October 2026 (31 months), which exceeds the 24-month minimum.

## Known issues

1. **October 2026 `no_of_banks_live_on_upi` came from a different path than the rest of the
   series.** The `product-statistic/tab/detail` endpoint's `2026-27` year range only returned
   April–September 2026 (`totalCount: 6`) when queried on 2026-11-08, even though the live page
   (filtered to `2026-27`, table view) displayed an October 2026 row with **758** banks live,
   volume 25,466.70 Mn and value ₹31,52,929.46 Cr — matching the volume/value already present in
   the `p2p-and-p2m-transactions` series for Oct-26. The banks-live figure (758) was read directly
   off the rendered table (screenshot-verified) rather than the JSON response. Everything else in
   `npci_monthly_banks_raw.json` comes straight from the JSON API.

> **Update, December 2026:** item 2 is out of date. Payment-size bands attributed to NPCI are
> listed at https://dataful.in/datasets/24392/; August and September 2026 merchant rows are in
> `data/clean/upi_merchant_size.csv`.

2. **NPCI does not publish a monthly ticket-size (transaction value bucket) series.** The
   `upi_ticket_size.csv` schema calls for `<=500`, `500-2000`, `>2000` buckets by month, by P2P/P2M
   type. Checked and ruled out:
   - NPCI Ecosystem Statistics tabs for UPI: Chargeback, Top 50 Member Performance, UPI
     Applications, P2P and P2M Transactions, Top 15 PSPs, Merchant Category Classification
     (`tab_name=mcc`, which is merchant-category-code, not ticket size), UPI Statewise
     Statistics, Top 50 Member Vol & Val — none break volume/value down by transaction-value
     bucket.
   - NPCI Product Statistics tabs (Daily/Monthly Statistics, Uptime, Downtime/Incidents, IPO
     Mandate Creation/Execution) — same result.
   - Dataful.in was checked as the fallback source named in the spec; its UPI datasets mirror
     the same NPCI ecosystem-statistics tables and do not add a ticket-size breakdown either.
   - The only public figure found is a single point-in-time statement, not a monthly series:
     NPCI MD & CEO Dilip Asbe said at the SBI Banking and Economics Conclave that **96% of UPI
     transactions are below ₹2,000** and that **around 75% of transaction volume falls outside
     the scope of the new MDR regime** (this second figure already nets out P2P and exempt
     small-merchant QR payments, not just the ticket-size cutoff). Source: News on Air, 24 Sep
     2026, "96% of UPI transactions below ₹2,000 and outside new MDR regime, says NPCI CEO
     Dilip Asbe" — https://newsonair.gov.in/96-of-upi-transactions-below-%e2%82%b92000-and-outside-new-mdr-regime-says-npci-ceo-dilip-asbe/
   - **Decision:** `upi_ticket_size.csv` holds only this one sourced data point (dated Sep
     2026, all-UPI, not split by P2P/P2M) instead of a monthly series, flagged as a single
     snapshot. The MDR sizing model (`src/mdr_model.py`) therefore treats the share of P2M
     value/volume above ₹2,000 as a **low/base/high assumption** calibrated around this figure
     rather than a value computed from a full monthly breakdown — documented in
     `docs/assumptions.md`. This is the same treatment the build guide already prescribes for
     `e`, `f`, and `c`, extended to this one additional unpublished parameter.

3. **RBI Payment System Indicators (`rbi_payments.csv`) and PhonePe Pulse were skipped.** Both
   are marked optional in the spec; skipped to keep the build inside the 2-hour scope. NPCI is
   the single, must-have source and was fully collected.

4. **P2P + P2M vs. total reconciliation.** Checked in `src/clean.py`: every month's
   `p_2_p_volume_mn + p_2_m_volume_mn` is compared against `total_volume_mn` from the same NPCI
   row (they are reported together in the same API response, so they reconcile by construction —
   no month exceeded a 1% gap).

5. **Provisional months.** NPCI labels the two most recent months in its own UI with an asterisk
   on some tabs. The build guide's `is_provisional` flag is applied to the latest 2 months in the
   collected range (September and October 2026) in `upi_monthly.csv` and `upi_p2p_p2m.csv`, per
   the cleaning rule, not because NPCI itself relabelled them — the raw JSON does not carry a
   published/provisional marker for these rows.
