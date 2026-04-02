-- ============================================================
-- 04a_step5_market.sql
-- S&P 500 Project — Step 5a: Market-level Advance-Decline Line
-- ============================================================
-- Input:  step2_ans
-- Output: cum_line_market, cum_line_ratio_market per date
--
-- SQL techniques: COUNT CASE WHEN, cumulative SUM() OVER (ORDER BY date)
-- ============================================================

SELECT
    date,
    SUM(net_adv) OVER (
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cum_line_market,
    ROUND(SUM(net_adv_ratio) OVER (
        ORDER BY date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ), 2) AS cum_line_ratio_market
FROM (
    SELECT
        date,
        adv_count - decl_count                          AS net_adv,
        1.0 * (adv_count - decl_count) / total_count   AS net_adv_ratio
    FROM (
        SELECT
            date,
            COUNT(CASE WHEN stock_return > 0 THEN 1 END) AS adv_count,
            COUNT(CASE WHEN stock_return < 0 THEN 1 END) AS decl_count,
            COUNT(*)                                      AS total_count
        FROM step2_ans
        GROUP BY date
    ) daily_counts
) net_adv_daily;
