"""
PostgreSQL connection settings for the S&P 500 project.

To set up: create a file called pwd.txt in the project root
and paste your PostgreSQL password there (just the password, nothing else).
"""

import os

DB_NAME = "sp500_project"
USER = "postgres"
HOST = "localhost"
PORT = "5432"

_pwd_file = os.path.join(os.path.dirname(__file__), "..", "pwd.txt")

with open(_pwd_file, "r") as f:
    PWD = f.read().strip()
