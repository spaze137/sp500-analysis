-- ============================================================
-- 02_step1_joins.sql
-- S&P 500 Project — Step 1: Join three tables (SQL)
-- ============================================================
-- Joins stocks, companies, and market_index into one view.
-- Each row = one stock on one date + sector info + index value.
--
-- Output view: step1_ans
-- Intermediate table: step2_start (filtered version used by Step 2)
-- ============================================================

-- Step 1: Join all three sources
DROP VIEW IF EXISTS step1_ans;

CREATE VIEW step1_ans AS
SELECT
    s.*,
    c.sector,
    c.industry,
    c.weight,
    m.sp500
FROM stocks s
LEFT JOIN companies c
    ON s.symbol = c.symbol
LEFT JOIN market_index m
    ON s.date = m.date;


-- Filter out rows where sp500 is NULL (dates not in the index file)
-- This table feeds directly into Step 2 SQL calculations.
DROP TABLE IF EXISTS step2_start;

CREATE TABLE step2_start AS
SELECT *
FROM step1_ans
WHERE sp500 IS NOT NULL;
