"""
Pandas-based analysis for the S&P 500 project.

This module covers:
- Step 3 (Pandas): Sector ranking, z-scores, leaders and laggards
- Step 4 (Pandas): VIX proxy construction and volatility regime classification

Both steps operate on DataFrames pulled from PostgreSQL (step2_ans),
not directly on SQL — all computation here is done in pandas.
"""

import numpy as np
import pandas as pd


# ── Step 3 ──────────────────────────────────────────────────────────────────

def step3_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute sector rankings, z-scores, and leader/laggard labels.

    Input:
        df — step2_ans pulled from PostgreSQL as a DataFrame.
             Must contain: date, symbol, sector, stock_return,
             market_adj_return, beta_60

    Steps:
        1. Calculate 20-day rolling volatility per stock.
        2. Rank each stock within its (sector, date) group by
           return, market-adjusted return, beta, and volatility.
        3. Compute sector-day z-scores for each metric.
        4. Flag sector leaders (rank == 1) and laggards (rank == max).

    Returns:
        df3_ranking — DataFrame with ranks, z-scores, and boolean flags.
    """
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["symbol", "date"])

    # Step 3.1: 20-day rolling volatility per stock
    df["volatility_20"] = (
        df.groupby("symbol")["stock_return"]
        .rolling(window=20, min_periods=20)
        .std()
        .reset_index(drop=True)
    )

    df3_ranking = df.dropna(subset=["volatility_20"]).copy()

    # Step 3.2: Rankings within (sector, date) groups
    df3_ranking["rank_return"] = (
        df3_ranking.groupby(["sector", "date"])["stock_return"]
        .rank(method="dense", ascending=False)
    )

    df3_ranking["rank_market_adj"] = (
        df3_ranking.groupby(["sector", "date"])["market_adj_return"]
        .rank(method="dense", ascending=False)
    )

    df3_ranking["rank_beta"] = (
        df3_ranking.groupby(["sector", "date"])["beta_60"]
        .rank(method="dense", ascending=False)
    )

    df3_ranking["rank_volatility"] = (
        df3_ranking.groupby(["sector", "date"])["volatility_20"]
        .rank(method="dense", ascending=True)
    )

    # Step 3.3: Sector averages and standard deviations for z-score calculation
    for metric in ["stock_return", "market_adj_return", "beta_60", "volatility_20"]:
        col_label = {
            "stock_return": "return",
            "market_adj_return": "market_adj",
            "beta_60": "beta",
            "volatility_20": "volatility",
        }[metric]

        df3_ranking[f"sector_avg_{col_label}"] = (
            df3_ranking.groupby(["sector", "date"])[metric].transform("mean")
        )
        df3_ranking[f"sector_std_{col_label}"] = (
            df3_ranking.groupby(["sector", "date"])[metric].transform("std")
        )

    # Step 3.4: Z-scores: (stock_metric - sector_avg) / sector_std
    df3_ranking["z_return"] = (
        (df3_ranking["stock_return"] - df3_ranking["sector_avg_return"])
        / df3_ranking["sector_std_return"]
    )

    df3_ranking["z_market_adj"] = (
        (df3_ranking["market_adj_return"] - df3_ranking["sector_avg_market_adj"])
        / df3_ranking["sector_std_market_adj"]
    )

    df3_ranking["z_beta"] = (
        (df3_ranking["beta_60"] - df3_ranking["sector_avg_beta"])
        / df3_ranking["sector_std_beta"]
    )

    df3_ranking["z_volatility"] = (
        (df3_ranking["volatility_20"] - df3_ranking["sector_avg_volatility"])
        / df3_ranking["sector_std_volatility"]
    )

    # Step 3.5: Leaders (rank == 1) and laggards (rank == max in group)
    df3_ranking["leader_return"] = df3_ranking["rank_return"] == 1
    df3_ranking["leader_market_adj"] = df3_ranking["rank_market_adj"] == 1
    df3_ranking["leader_beta"] = df3_ranking["rank_beta"] == 1
    df3_ranking["leader_volatility"] = df3_ranking["rank_volatility"] == 1

    df3_ranking["laggard_return"] = (
        df3_ranking["rank_return"]
        == df3_ranking.groupby(["sector", "date"])["rank_return"].transform("max")
    )

    df3_ranking["laggard_market_adj"] = (
        df3_ranking["rank_market_adj"]
        == df3_ranking.groupby(["sector", "date"])["rank_market_adj"].transform("max")
    )

    df3_ranking["laggard_beta"] = (
        df3_ranking["rank_beta"]
        == df3_ranking.groupby(["sector", "date"])["rank_beta"].transform("max")
    )

    df3_ranking["laggard_volatility"] = (
        df3_ranking["rank_volatility"]
        == df3_ranking.groupby(["sector", "date"])["rank_volatility"].transform("max")
    )

    return df3_ranking


# ── Step 4 ──────────────────────────────────────────────────────────────────

def step4_regimes(df3_ranking: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Build a VIX proxy and classify each trading day into a volatility regime.

    Input:
        df3_ranking — output of step3_ranking(), must contain: date, symbol, volatility_20

    Steps:
        1. Average volatility_20 across all stocks per day, annualize × 100 → VIX_proxy.
        2. Classify into regimes: low (<15), normal (15–25), high (25–40), extreme (>40).
        3. Detect regime transitions and compute duration of each continuous episode.

    Returns:
        df4_VIX            — daily VIX proxy with regime label and transition flag
        df4_durations_fully — start/end dates and duration of each regime episode
        tot_dur             — total days spent in each regime over the full sample
    """
    df4 = df3_ranking[["date", "symbol", "volatility_20"]].copy()

    # Step 4.1: VIX proxy — cross-stock mean volatility, annualized
    series_VIX = df4.groupby("date")["volatility_20"].mean() * np.sqrt(252) * 100

    df4_VIX = series_VIX.to_frame().reset_index(drop=False)
    df4_VIX = df4_VIX.rename(columns={"volatility_20": "VIX_proxy"})

    # Step 4.2: Regime classification
    df4_VIX.loc[df4_VIX["VIX_proxy"] < 15, "regime"] = "low"
    df4_VIX.loc[(df4_VIX["VIX_proxy"] >= 15) & (df4_VIX["VIX_proxy"] < 25), "regime"] = "normal"
    df4_VIX.loc[(df4_VIX["VIX_proxy"] >= 25) & (df4_VIX["VIX_proxy"] < 40), "regime"] = "high"
    df4_VIX.loc[df4_VIX["VIX_proxy"] >= 40, "regime"] = "extreme"

    # Step 4.3: Transitions
    df4_VIX["transition"] = False
    df4_VIX.loc[df4_VIX["regime"] != df4_VIX["regime"].shift(1), "transition"] = True
    df4_VIX.iloc[0, 3] = False  # first row has no previous observation

    # Step 4.4: Duration of each continuous regime episode
    df4_dur_prep = df4_VIX.copy()
    df4_dur_prep["regime_group"] = df4_dur_prep["transition"].cumsum()

    df4_durations_fully = (
        df4_dur_prep.groupby("regime_group")
        .agg(
            regime=("regime", "first"),
            start_date=("date", "min"),
            end_date=("date", "max"),
            duration_days=("date", "count"),
        )
        .reset_index(drop=True)
    )

    # Step 4.5: Total days per regime
    tot_dur = (
        df4_VIX.groupby("regime")
        .agg(total_duration=("date", "count"))
        .reset_index(drop=False)[["regime", "total_duration"]]
    )

    return df4_VIX, df4_durations_fully, tot_dur
