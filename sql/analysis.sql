-- UPI MDR Analysis -- sql/analysis.sql
-- All queries read directly from the tidy CSVs in data/clean/ via DuckDB's read_csv_auto.
-- Run from notebooks/upi_mdr_analysis.ipynb, which executes each of these in order.

-- ============================================================================
-- 1. Monthly trend: volume, value and average ticket size per month.
--    Average ticket size (Rs) = value_cr * 10,000,000 / (volume_mn * 1,000,000)
--                              = value_cr * 10 / volume_mn   (crore -> rupees, mn -> units)
-- ============================================================================
SELECT
    month,
    volume_mn,
    value_cr,
    ROUND(value_cr * 10 / volume_mn, 2) AS avg_ticket_size_rupees,
    is_provisional
FROM read_csv_auto('data/clean/upi_monthly.csv')
ORDER BY month;


-- ============================================================================
-- 2. Growth: month-over-month and year-over-year growth, using LAG().
-- ============================================================================
SELECT
    month,
    volume_mn,
    value_cr,
    ROUND(100.0 * (volume_mn - LAG(volume_mn, 1) OVER (ORDER BY month)) / LAG(volume_mn, 1) OVER (ORDER BY month), 2) AS volume_mom_growth_pct,
    ROUND(100.0 * (value_cr - LAG(value_cr, 1) OVER (ORDER BY month)) / LAG(value_cr, 1) OVER (ORDER BY month), 2) AS value_mom_growth_pct,
    ROUND(100.0 * (volume_mn - LAG(volume_mn, 12) OVER (ORDER BY month)) / LAG(volume_mn, 12) OVER (ORDER BY month), 2) AS volume_yoy_growth_pct,
    ROUND(100.0 * (value_cr - LAG(value_cr, 12) OVER (ORDER BY month)) / LAG(value_cr, 12) OVER (ORDER BY month), 2) AS value_yoy_growth_pct
FROM read_csv_auto('data/clean/upi_monthly.csv')
ORDER BY month;


-- ============================================================================
-- 3. Rolling average: 3-month rolling volume.
-- ============================================================================
SELECT
    month,
    volume_mn,
    ROUND(AVG(volume_mn) OVER (ORDER BY month ROWS 2 PRECEDING), 2) AS volume_3mo_rolling_avg_mn
FROM read_csv_auto('data/clean/upi_monthly.csv')
ORDER BY month;


-- ============================================================================
-- 4. P2P vs P2M share: share of volume vs share of value per month.
--    Expectation: P2M leads on volume share, P2P leads on value share
--    (merchant payments are typically smaller-ticket; P2P transfers run larger).
-- ============================================================================
WITH totals AS (
    SELECT month, SUM(volume_mn) AS total_volume_mn, SUM(value_cr) AS total_value_cr
    FROM read_csv_auto('data/clean/upi_p2p_p2m.csv')
    GROUP BY month
)
SELECT
    p.month,
    p.type,
    p.volume_mn,
    p.value_cr,
    ROUND(100.0 * p.volume_mn / t.total_volume_mn, 2) AS volume_share_pct,
    ROUND(100.0 * p.value_cr / t.total_value_cr, 2) AS value_share_pct
FROM read_csv_auto('data/clean/upi_p2p_p2m.csv') p
JOIN totals t ON p.month = t.month
ORDER BY p.month, p.type;


-- ============================================================================
-- 5. Ticket-size mix: share of P2M volume and value in the >2000 bucket per month.
--    NOTE: NPCI does not publish a monthly ticket-size series -- see
--    docs/data_issues.md. upi_ticket_size.csv holds a single ALL-UPI snapshot
--    (Sep 2026), not a P2M-only monthly series, so this query reports what is
--    actually available rather than a fabricated monthly breakdown.
-- ============================================================================
SELECT
    month,
    type,
    bucket,
    volume_share_pct,
    value_share_pct
FROM read_csv_auto('data/clean/upi_ticket_size.csv')
ORDER BY month, bucket;


-- ============================================================================
-- 6. MDR segment size: P2M value and volume above Rs 2,000 for the last 3
--    pre-MDR months (Jul-Sep 2026), averaged.
--    NPCI does not publish the >2000 split for P2M directly (see query 5 and
--    docs/data_issues.md / docs/assumptions.md), so this query reports the
--    *total* P2M value/volume for Jul-Sep 2026 -- the base the MDR model
--    applies its low/base/high ">2000 share" assumption to.
-- ============================================================================
SELECT
    ROUND(AVG(volume_mn), 2) AS avg_p2m_volume_mn_jul_sep_2026,
    ROUND(AVG(value_cr), 2) AS avg_p2m_value_cr_jul_sep_2026
FROM read_csv_auto('data/clean/upi_p2p_p2m.csv')
WHERE type = 'P2M' AND month IN ('2026-07', '2026-08', '2026-09');


-- ============================================================================
-- 7. Record months: RANK() of months by volume. Is the latest month a record?
-- ============================================================================
SELECT
    month,
    volume_mn,
    RANK() OVER (ORDER BY volume_mn DESC) AS volume_rank
FROM read_csv_auto('data/clean/upi_monthly.csv')
ORDER BY volume_rank;


-- ============================================================================
-- 8. Before/after (optional): Oct-Nov 2026 vs the 3-month pre-MDR trend
--    (Jul-Sep 2026) for P2M. The MDR took effect 15 Oct 2026, so October is a
--    half-month transition and should be labelled early/provisional; November
--    data is not yet available in this collection (latest month is Oct 2026).
-- ============================================================================
WITH pre_mdr AS (
    SELECT ROUND(AVG(volume_mn), 2) AS avg_volume_mn, ROUND(AVG(value_cr), 2) AS avg_value_cr
    FROM read_csv_auto('data/clean/upi_p2p_p2m.csv')
    WHERE type = 'P2M' AND month IN ('2026-07', '2026-08', '2026-09')
),
post_mdr AS (
    SELECT month, volume_mn, value_cr
    FROM read_csv_auto('data/clean/upi_p2p_p2m.csv')
    WHERE type = 'P2M' AND month IN ('2026-10', '2026-11')
)
SELECT
    post_mdr.month,
    post_mdr.volume_mn,
    pre_mdr.avg_volume_mn AS pre_mdr_avg_volume_mn,
    ROUND(100.0 * (post_mdr.volume_mn - pre_mdr.avg_volume_mn) / pre_mdr.avg_volume_mn, 2) AS volume_change_pct,
    post_mdr.value_cr,
    pre_mdr.avg_value_cr AS pre_mdr_avg_value_cr,
    ROUND(100.0 * (post_mdr.value_cr - pre_mdr.avg_value_cr) / pre_mdr.avg_value_cr, 2) AS value_change_pct,
    'early/provisional -- MDR effective mid-month, one post-MDR month in scope' AS note
FROM post_mdr, pre_mdr
ORDER BY post_mdr.month;
