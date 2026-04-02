-- ============================================================
-- 03_step2_returns_beta.sql
-- S&P 500 Project — Step 2: Returns and Beta (SQL)
-- ============================================================
-- Calculates daily stock returns, market returns,
-- market-adjusted returns, and 60-day rolling beta.
--
-- Input:  step2_start (from 02_step1_joins.sql)
-- Output: step2_ans
--
-- SQL techniques: LAG, CORR, STDDEV_SAMP, window functions
-- ============================================================


-- Step 2a: Daily returns (stock and market) using LAG
DROP TABLE IF EXISTS step2_returns;

CREATE TABLE step2_returns AS
SELECT
    final.*,
    stock_return - market_return AS market_adj_return
FROM (
    SELECT
        s.date,
        symbol,
        adj_close,
        adj_close / LAG(adj_close) OVER (PARTITION BY symbol ORDER BY s.date ASC) - 1 AS stock_return,
        market_return,
        s.sector,
        s.industry,
        s.weight
    FROM step2_start s
    LEFT JOIN (
        SELECT
            m.date,
            m.sp500,
            sp500 / LAG(sp500) OVER () - 1 AS market_return
        FROM market_index m
    ) m ON s.date = m.date
    ORDER BY symbol, s.date
) AS final
WHERE stock_return IS NOT NULL
  AND market_return IS NOT NULL;


-- Step 2b: 60-day rolling beta
-- Beta = CORR(stock_return, market_return) * STDDEV(stock) / STDDEV(market)
-- over a 60-row window per stock, ordered by date.
DROP TABLE IF EXISTS step2_ans;

CREATE TABLE step2_ans AS
SELECT
    final.date,
    final.symbol,
    final.adj_close,
    final.sector,
    final.industry,
    final.weight,
    final.stock_return,
    final.market_return,
    final.market_adj_return,
    corr_60 * std_stock_60 / std_market_60 AS beta_60
FROM (
    SELECT
        s_ret.*,
        CORR(stock_return, market_return) OVER (
            PARTITION BY symbol ORDER BY date ASC
            ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
        ) AS corr_60,
        STDDEV_SAMP(stock_return) OVER (
            PARTITION BY symbol ORDER BY date ASC
            ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
        ) AS std_stock_60,
        STDDEV_SAMP(market_return) OVER (
            PARTITION BY symbol ORDER BY date ASC
            ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
        ) AS std_market_60,
        COUNT(*) OVER (
            PARTITION BY symbol ORDER BY date
            ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
        ) AS n_obs_60
    FROM step2_returns s_ret
) final
WHERE corr_60      IS NOT NULL
  AND std_stock_60 IS NOT NULL
  AND std_market_60 IS NOT NULL
  AND n_obs_60 = 60;
