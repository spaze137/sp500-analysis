"""
Database utility functions for the S&P 500 project.

Contains helpers for connecting to PostgreSQL, running queries,
and loading large datasets in batches.
"""

import pandas as pd
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from psycopg2.extras import execute_batch

from config.db_config import DB_NAME, USER, PWD, HOST, PORT


def connect(
    db_nm: str = "postgres",
    pwd: str = PWD,
    usr_nm: str = USER,
    host: str = HOST,
    port: str = PORT,
) -> psycopg2.extensions.connection | None:
    """Open a connection to a PostgreSQL database. Returns the connection object."""
    conn = None
    try:
        conn = psycopg2.connect(
            dbname=db_nm,
            user=usr_nm,
            password=pwd,
            host=host,
            port=port,
        )
    except Exception as e:
        print(f"Failed to connect to database. Error: {str(e)}")
    else:
        print(f"Connected to database {db_nm}")
    finally:
        return conn


def create_database(
    db_name: str,
    usr_nm: str = USER,
    pwd: str = PWD,
    host: str = HOST,
    port: str = PORT,
) -> None:
    """Create a new PostgreSQL database if it does not already exist."""
    conn = psycopg2.connect(
        dbname="postgres",
        user=usr_nm,
        password=pwd,
        host=host,
        port=port,
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    try:
        cur.execute(f"CREATE DATABASE {db_name};")
    except Exception as e:
        print(f"Failed to create database '{db_name}'. Error: {str(e)}")
    else:
        print(f"Database '{db_name}' created.")
    finally:
        cur.close()
        conn.close()


def show_res_of_query(qr: str, cr: psycopg2.extensions.cursor) -> pd.DataFrame:
    """Execute a SELECT query and return the result as a pandas DataFrame."""
    cr.execute(qr)
    rows = cr.fetchall()
    cols = [desc[0] for desc in cr.description]
    return pd.DataFrame(rows, columns=cols)


def load_stocks_in_chunks(df: pd.DataFrame, chunk_size: int = 50000) -> None:
    """
    Insert the stocks DataFrame into the SQL table in batches.
    Used because the stocks table has ~600k rows — loading all at once is slow.
    """
    insert_stocks = """
    INSERT INTO stocks (
        date, symbol, adj_close, close, high, low, open, volume
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
    """
    total_rows = len(df)

    for start in range(0, total_rows, chunk_size):
        end = min(start + chunk_size, total_rows)
        chunk = df.iloc[start:end]

        conn = connect(DB_NAME)
        cur = conn.cursor()
        rows = list(chunk.itertuples(index=False, name=None))
        execute_batch(cur, insert_stocks, rows, page_size=5000)
        conn.commit()

        print(f"Loaded rows {start} to {end} out of {total_rows}")
        cur.close()
        conn.close()

    print("stocks loaded.")
