-- ============================================================
-- 04b_step5_sectors.sql
-- S&P 500 Project — Step 5b: Sector-level Advance-Decline Line
-- ============================================================
-- Input:  step2_ans
-- Output: cum_line, cum_line_ratio per (date, sector)
--
-- SQL techniques: COUNT CASE WHEN, cumulative SUM() OVER (PARTITION BY sector ORDER BY date)
-- ============================================================

SELECT
    date,
    sector,
    SUM(net_adv) OVER (
        PARTITION BY sector
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cum_line,
    ROUND(SUM(net_adv_ratio) OVER (
        PARTITION BY sector
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ), 2) AS cum_line_ratio
FROM (
    SELECT
        date,
        sector,
        adv_count - decl_count                          AS net_adv,
        1.0 * (adv_count - decl_count) / total_count   AS net_adv_ratio
    FROM (
        SELECT
            date,
            sector,
            COUNT(CASE WHEN stock_return > 0 THEN 1 END) AS adv_count,
            COUNT(CASE WHEN stock_return < 0 THEN 1 END) AS decl_count,
            COUNT(*)                                      AS total_count
        FROM step2_ans
        GROUP BY date, sector
        ORDER BY sector, date
    ) sector_daily_counts
) net_adv_sector;
