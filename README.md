# S&P 500 Market Analysis — Python + PostgreSQL

A data analysis project built on historical S&P 500 stock data.
The pipeline combines **SQL** (PostgreSQL) for data integration and time-series calculations
with **pandas** for cross-sectional analysis and regime classification.

**Dataset:** [S&P 500 Stocks — Kaggle](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks)
— three CSV files: daily stock prices (~600k rows), company metadata, and S&P 500 index values.

---

## What This Project Does

The analysis is split into five steps, each building on the previous one:

| Step | Description | Tool |
|------|-------------|------|
| 0 | Load and clean raw data, create PostgreSQL database | Python / pandas |
| 1 | Join three data sources into one analytical table | **SQL** |
| 2 | Calculate daily returns, market-adjusted returns, and 60-day rolling beta | **SQL** |
| 3 | Rank stocks within each sector, compute z-scores, identify leaders and laggards | pandas |
| 4 | Build a VIX proxy from stock volatility, classify market regimes | pandas |
| 5 | Calculate advance-decline lines for the market and each sector | **SQL** |

---

## Project Structure

```
sp500-analysis/
│
├── README.md
├── requirements.txt              # Python dependencies
├── .gitignore
├── pwd.txt.example               # Template for PostgreSQL password file
│
├── SP500_analysis.ipynb          # Main notebook — run from project root
│
├── config/
│   └── db_config.py              # Database connection settings
│
├── sql/
│   ├── 01_schema.sql             # Table definitions (stocks, companies, market_index)
│   ├── 02_step1_joins.sql        # Step 1: JOIN three tables → step1_ans, step2_start
│   ├── 03_step2_returns_beta.sql # Step 2: returns + 60-day beta → step2_ans
│   ├── 04a_step5_market.sql      # Step 5a: market-level advance-decline line
│   └── 04b_step5_sectors.sql     # Step 5b: sector-level advance-decline line
│
├── src/
│   ├── db_utils.py               # connect(), show_res_of_query(), load_stocks_in_chunks()
│   ├── data_loader.py            # load CSVs → clean → push to PostgreSQL
│   ├── analysis.py               # Step 3 (ranking + z-scores) and Step 4 (regimes)
│   └── visualization.py          # Three charts
│
└── data/                         # Not tracked by git — add CSV files here manually
    ├── sp500_stocks.csv
    ├── sp500_companies.csv
    └── sp500_index.csv
```

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/spaze137/sp500-analysis.git
cd sp500-analysis
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up PostgreSQL

Make sure PostgreSQL is running locally. Then create a `pwd.txt` file in the project root
with your PostgreSQL password (just the password, nothing else):

```bash
echo "your_password" > pwd.txt
```

You can use `pwd.txt.example` as a reference.

### 4. Download the dataset

Download the three CSV files from [Kaggle](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks)
and place them in the `data/` folder:
- `sp500_stocks.csv`
- `sp500_companies.csv`
- `sp500_index.csv`

### 5. Open the notebook

Open Jupyter from the **project root folder** (`sp500-analysis/`):

```bash
jupyter notebook SP500_analysis.ipynb
```

Run the cells from top to bottom. Step 0 will create the database and load all data —
this takes a few minutes because the stocks table has ~600k rows.

---

## Steps in Detail

### Step 0 — Data Preparation
The three CSV files are loaded into pandas, cleaned (column renaming, date formatting,
dropping rows with missing adjusted close prices), and pushed to PostgreSQL.
The stocks table is loaded in batches of 50,000 rows to keep things stable.

**SQL tables created:** `stocks`, `companies`, `market_index`

---

### Step 1 — Joins (SQL)
The three tables are joined into a single view using `LEFT JOIN`:
- `stocks` as the base table
- `companies` joined by `symbol` to add sector and industry info
- `market_index` joined by `date` to add the daily S&P 500 value

Rows where the index value is `NULL` (dates outside the index file range) are filtered out
and stored in a separate table for Step 2.

**Output:** view `step1_ans`, table `step2_start`

---

### Step 2 — Returns and Beta (SQL)
Daily returns are calculated using the `LAG` window function:
`stock_return = adj_close / LAG(adj_close) - 1`

Market-adjusted return is `stock_return - market_return`.

60-day rolling beta is approximated as:
`beta = CORR(stock_return, market_return) × STDDEV(stock) / STDDEV(market)`
computed over a 60-row window per stock using `CORR` and `STDDEV_SAMP`.

**Output:** table `step2_ans`

---

### Step 3 — Ranking and Z-Scores (pandas)
`step2_ans` is pulled into a DataFrame. For each `(sector, date)` group, stocks are ranked
by return, market-adjusted return, beta, and 20-day rolling volatility.

Sector-relative z-scores are computed as:
`z = (stock_metric - sector_mean) / sector_std`

Boolean flags mark the sector leader (rank 1) and laggard (rank max) for each metric.

**Output:** DataFrame `df3_ranking`

---

### Step 4 — Volatility Regimes (pandas)
A VIX proxy is built by averaging `volatility_20` across all stocks per day
and annualizing: `VIX_proxy = mean(volatility_20) × √252 × 100`

Each trading day is classified into one of four regimes:

| Regime  | VIX proxy range |
|---------|----------------|
| Low     | < 15           |
| Normal  | 15 – 25        |
| High    | 25 – 40        |
| Extreme | > 40           |

Regime transitions are detected using `shift()`, and each continuous episode
is grouped and summarized with start date, end date, and duration in trading days.

**Output:** DataFrames `df4_VIX`, `df4_durations_fully`, `tot_dur`

---

### Step 5 — Advance-Decline Line (SQL)
For each date (and each sector separately), the number of advancing and declining stocks
is counted using `COUNT(CASE WHEN ...)`. The cumulative sum of `net_adv = adv_count - decl_count`
gives the standard advance-decline line.

A normalized version `net_adv / total_count` is also computed to make the
market-level and sector-level lines comparable despite differences in group size.

**Output:** DataFrames `df5_market_sql`, `df5_sectors_sql`

---

## Visualizations

Three charts are produced at the end of the notebook:

**1. Normalized Advance-Decline Line — Sectors vs Market**
Cumulative net advances normalized by group size. The market line (bold) is plotted
alongside all individual sectors.

**2. Average Market-Adjusted Return by Sector and Regime**
A heatmap showing how each sector performed relative to the market
across different volatility regimes.

**3. Market Breadth with Regime Shading**
The normalized market A/D line with colored background bands marking
low / normal / high / extreme volatility periods.

---

## SQL Techniques Used

- `LEFT JOIN` across three tables on different keys
- `LAG` for first-difference return calculations
- `CORR`, `STDDEV_SAMP` as window aggregates over 60-row rolling windows
- `PARTITION BY` with `ORDER BY` for per-stock time-series operations
- `CASE WHEN` inside `COUNT` for conditional aggregation
- Cumulative `SUM() OVER (ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`

## pandas Techniques Used

- `groupby` + `rolling` for per-stock time-series metrics
- `groupby` + `rank` and `transform` for within-group cross-sectional calculations
- `shift` and `cumsum` for regime transition detection
- Boolean masking for leader/laggard identification
- `pivot` and `merge` for visualization prep
