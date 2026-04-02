"""
Data loading and preparation for the S&P 500 project.

This module handles:
- Reading the three raw CSV files
- Cleaning and standardizing the DataFrames
- Creating PostgreSQL tables and inserting the cleaned data

SQL tables created here (Step 0):
    stocks, companies, market_index
"""

import pandas as pd
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from psycopg2.extras import execute_batch

from config.db_config import DB_NAME, USER, PWD, HOST, PORT
from src.db_utils import connect, create_database, load_stocks_in_chunks


def load_raw_data(
    stocks_path: str = "data/sp500_stocks.csv",
    companies_path: str = "data/sp500_companies.csv",
    index_path: str = "data/sp500_index.csv",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the three raw CSV files and return them as DataFrames."""
    stocks = pd.read_csv(stocks_path)
    companies = pd.read_csv(companies_path)
    index = pd.read_csv(index_path)
    return stocks, companies, index


def clean_data(
    stocks: pd.DataFrame,
    companies: pd.DataFrame,
    index: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Standardize column names, fix date types, sort, and drop rows with null adj_close.

    Returns:
        stocks_clean, companies_clean, index_clean
    """
    stocks_clean = stocks.copy()
    companies_clean = companies.copy()
    index_clean = index.copy()

    # Rename columns to snake_case
    stocks_clean = stocks_clean.rename(columns={
        "Date": "date",
        "Symbol": "symbol",
        "Adj Close": "adj_close",
        "Close": "close",
        "High": "high",
        "Low": "low",
        "Open": "open",
        "Volume": "volume",
    })

    companies_clean = companies_clean.rename(columns={
        "Exchange": "exchange",
        "Symbol": "symbol",
        "Shortname": "shortname",
        "Longname": "longname",
        "Sector": "sector",
        "Industry": "industry",
        "Currentprice": "current_price",
        "Marketcap": "market_cap",
        "Ebitda": "ebitda",
        "Revenuegrowth": "revenue_growth",
        "City": "city",
        "State": "state",
        "Country": "country",
        "Fulltimeemployees": "fulltime_employees",
        "Longbusinesssummary": "long_business_summary",
        "Weight": "weight",
    })

    index_clean = index_clean.rename(columns={
        "Date": "date",
        "S&P500": "sp500",
    })

    # Fix date types
    stocks_clean["date"] = pd.to_datetime(stocks_clean["date"])
    index_clean["date"] = pd.to_datetime(index_clean["date"])

    # Drop rows where adj_close is missing — needed for return calculations later
    stocks_clean = stocks_clean.dropna(subset=["adj_close"]).copy()

    # Sort
    stocks_clean = stocks_clean.sort_values(["symbol", "date"]).reset_index(drop=True)
    companies_clean = companies_clean.sort_values("symbol").reset_index(drop=True)
    index_clean = index_clean.sort_values("date").reset_index(drop=True)

    # Convert datetime to date (psycopg2 works better with date objects for DATE columns)
    stocks_clean["date"] = stocks_clean["date"].dt.date
    index_clean["date"] = index_clean["date"].dt.date

    return stocks_clean, companies_clean, index_clean


def setup_database(
    stocks_clean: pd.DataFrame,
    companies_clean: pd.DataFrame,
    index_clean: pd.DataFrame,
) -> None:
    """
    Create SQL tables and insert cleaned data into PostgreSQL.

    Tables created: stocks, companies, market_index
    Uses batch loading for the stocks table (~600k rows).
    """
    create_database(DB_NAME)

    # Kill any zombie connections left from previous notebook runs.
    # In Jupyter, if a cell fails mid-execution, the psycopg2 connection
    # stays open and holds locks on the tables. This prevents DROP TABLE
    # from acquiring the lock, causing the cell to hang indefinitely.
    admin_conn = psycopg2.connect(
        dbname="postgres", user=USER, password=PWD, host=HOST, port=PORT
    )
    admin_conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    admin_cur = admin_conn.cursor()
    admin_cur.execute(f"""
        SELECT pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE datname = '{DB_NAME}'
          AND pid != pg_backend_pid();
    """)
    admin_cur.close()
    admin_conn.close()
    print("Terminated lingering connections (if any).")

    conn = connect(DB_NAME)
    cur = conn.cursor()

    # Drop views first (they depend on the base tables, so tables can't be dropped without this)
    # Then drop the tables themselves with CASCADE to catch any remaining dependencies
    cur.execute("""
        DROP VIEW IF EXISTS step1_ans;

        DROP TABLE IF EXISTS step2_ans CASCADE;
        DROP TABLE IF EXISTS step2_returns CASCADE;
        DROP TABLE IF EXISTS step2_start CASCADE;
        DROP TABLE IF EXISTS stocks CASCADE;
        DROP TABLE IF EXISTS companies CASCADE;
        DROP TABLE IF EXISTS market_index CASCADE;
    """)

    # Create tables
    cur.execute("""
        CREATE TABLE companies (
            exchange TEXT,
            symbol TEXT PRIMARY KEY,
            shortname TEXT,
            longname TEXT,
            sector TEXT,
            industry TEXT,
            current_price DOUBLE PRECISION,
            market_cap BIGINT,
            ebitda DOUBLE PRECISION,
            revenue_growth DOUBLE PRECISION,
            city TEXT,
            state TEXT,
            country TEXT,
            fulltime_employees DOUBLE PRECISION,
            long_business_summary TEXT,
            weight DOUBLE PRECISION
        );
    """)

    cur.execute("""
        CREATE TABLE market_index (
            date DATE PRIMARY KEY,
            sp500 DOUBLE PRECISION
        );
    """)

    cur.execute("""
        CREATE TABLE stocks (
            date DATE,
            symbol TEXT,
            adj_close DOUBLE PRECISION,
            close DOUBLE PRECISION,
            high DOUBLE PRECISION,
            low DOUBLE PRECISION,
            open DOUBLE PRECISION,
            volume DOUBLE PRECISION,
            PRIMARY KEY (symbol, date)
        );
    """)

    print("Tables created.")
    conn.commit()  # Commit DDL so tables exist even if the insert step fails

    # Insert companies
    companies_rows = list(companies_clean.itertuples(index=False, name=None))
    insert_companies = """
        INSERT INTO companies (
            exchange, symbol, shortname, longname, sector, industry,
            current_price, market_cap, ebitda, revenue_growth,
            city, state, country, fulltime_employees,
            long_business_summary, weight
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """
    execute_batch(cur, insert_companies, companies_rows, page_size=1000)
    print("companies loaded.")

    # Insert market index
    index_rows = list(index_clean.itertuples(index=False, name=None))
    insert_index = """
        INSERT INTO market_index (date, sp500)
        VALUES (%s, %s);
    """
    execute_batch(cur, insert_index, index_rows, page_size=1000)
    conn.commit()
    print("market_index loaded.")

    cur.close()
    conn.close()

    # Insert stocks in chunks (large table)
    load_stocks_in_chunks(stocks_clean)
