-- ============================================================
-- 01_schema.sql
-- S&P 500 Project — Table definitions (Step 0 setup)
-- ============================================================
-- Run this once to create the three base tables.
-- Data is inserted by src/data_loader.py (Python/pandas).
-- ============================================================

DROP VIEW IF EXISTS step1_ans;
DROP TABLE IF EXISTS step2_ans CASCADE;
DROP TABLE IF EXISTS step2_returns CASCADE;
DROP TABLE IF EXISTS step2_start CASCADE;
DROP TABLE IF EXISTS stocks CASCADE;
DROP TABLE IF EXISTS companies CASCADE;
DROP TABLE IF EXISTS market_index CASCADE;

CREATE TABLE companies (
    exchange               TEXT,
    symbol                 TEXT PRIMARY KEY,
    shortname              TEXT,
    longname               TEXT,
    sector                 TEXT,
    industry               TEXT,
    current_price          DOUBLE PRECISION,
    market_cap             BIGINT,
    ebitda                 DOUBLE PRECISION,
    revenue_growth         DOUBLE PRECISION,
    city                   TEXT,
    state                  TEXT,
    country                TEXT,
    fulltime_employees     DOUBLE PRECISION,
    long_business_summary  TEXT,
    weight                 DOUBLE PRECISION
);

CREATE TABLE market_index (
    date   DATE PRIMARY KEY,
    sp500  DOUBLE PRECISION
);

CREATE TABLE stocks (
    date      DATE,
    symbol    TEXT,
    adj_close DOUBLE PRECISION,
    close     DOUBLE PRECISION,
    high      DOUBLE PRECISION,
    low       DOUBLE PRECISION,
    open      DOUBLE PRECISION,
    volume    DOUBLE PRECISION,
    PRIMARY KEY (symbol, date)
);
