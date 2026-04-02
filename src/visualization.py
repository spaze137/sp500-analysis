"""
Visualization functions for the S&P 500 project.

Three charts:
    1. Normalized advance-decline line: sectors vs market (Step 5 output)
    2. Heatmap: average market-adjusted return by sector and volatility regime
       (combines Step 3 and Step 4 outputs)
    3. Market breadth line with volatility regime shading
       (combines Step 4 and Step 5 outputs)
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns


def plot_advance_decline(
    df5_sectors_sql: pd.DataFrame,
    df5_market_sql: pd.DataFrame,
) -> None:
    """
    Plot the normalized cumulative advance-decline line for each sector
    and the overall market on the same chart.

    Inputs:
        df5_sectors_sql — sector-level A/D output from Step 5 SQL query
        df5_market_sql  — market-level A/D output from Step 5 SQL query
    """
    df5_sectors_ratio = df5_sectors_sql.pivot(
        index="date",
        columns="sector",
        values="cum_line_ratio",
    )

    df5_market_ratio = df5_market_sql.set_index("date").rename(
        columns={"cum_line_ratio_market": "Market"}
    )

    df_plot_1 = df5_sectors_ratio.merge(
        df5_market_ratio[["Market"]],
        left_index=True,
        right_index=True,
        how="left",
    )

    ordered_cols = ["Market"] + [col for col in df_plot_1.columns if col != "Market"]

    plt.figure(figsize=(14, 8))

    for col in ordered_cols:
        if col == "Market":
            plt.plot(df_plot_1.index, df_plot_1[col], linewidth=3, label=col)
        else:
            plt.plot(df_plot_1.index, df_plot_1[col], alpha=0.55, label=col)

    plt.title("Normalized Advance-Decline Line: Sectors vs Market")
    plt.ylabel("Cumulative Net Advances / Group Size")
    plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.show()


def plot_heatmap(
    df3_ranking: pd.DataFrame,
    df4_VIX: pd.DataFrame,
) -> None:
    """
    Heatmap of average market-adjusted return by sector and volatility regime.

    Inputs:
        df3_ranking — output of step3_ranking() from analysis.py
        df4_VIX     — daily VIX proxy with regime labels from step4_regimes()
    """
    df_plot_2 = (
        df3_ranking[["date", "symbol", "sector", "market_adj_return"]]
        .merge(df4_VIX[["date", "regime"]], on="date", how="left")
        .groupby(["sector", "regime"], as_index=False)["market_adj_return"]
        .mean()
        .pivot(index="sector", columns="regime", values="market_adj_return")
    )

    df_plot_2_pct = df_plot_2 * 100
    annot_labels = df_plot_2_pct.round(2).astype(str) + "%"

    plt.figure(figsize=(10, 7))

    sns.heatmap(
        df_plot_2_pct,
        annot=annot_labels,
        fmt="",
        cmap="RdYlGn",
        center=0,
        linewidths=0.5,
    )

    plt.title("Average Market-Adjusted Return by Sector and Volatility Regime")
    plt.xlabel("")
    plt.ylabel("")
    plt.tight_layout()
    plt.show()


def plot_market_breadth_with_regimes(
    df5_market_sql: pd.DataFrame,
    df4_VIX: pd.DataFrame,
) -> None:
    """
    Market breadth line (normalized A/D) with volatility regime shading in the background.

    Inputs:
        df5_market_sql — market-level A/D output from Step 5 SQL query
        df4_VIX        — daily VIX proxy with regime labels from step4_regimes()
    """
    regime_colors = {
        "low": "lightblue",
        "normal": "lightgreen",
        "high": "khaki",
        "extreme": "lightcoral",
    }

    df_ad = df5_market_sql.copy()
    df_ad["date"] = pd.to_datetime(df_ad["date"])

    df_reg = df4_VIX[["date", "regime"]].copy()
    df_reg["date"] = pd.to_datetime(df_reg["date"])
    df_reg = df_reg.sort_values("date")

    df_plot = (
        df_ad[["date", "cum_line_ratio_market"]]
        .merge(df_reg, on="date", how="left")
        .sort_values("date")
    )

    plt.figure(figsize=(14, 7))

    plt.plot(
        df_plot["date"],
        df_plot["cum_line_ratio_market"],
        color="black",
        linewidth=2.5,
        label="Market A/D Line (normalized)",
    )

    # Shade background by regime
    start_idx = 0
    for i in range(1, len(df_plot)):
        if df_plot["regime"].iloc[i] != df_plot["regime"].iloc[i - 1]:
            regime = df_plot["regime"].iloc[i - 1]
            plt.axvspan(
                df_plot["date"].iloc[start_idx],
                df_plot["date"].iloc[i],
                color=regime_colors.get(regime, "lightgray"),
                alpha=0.18,
            )
            start_idx = i

    # Shade the last segment
    last_regime = df_plot["regime"].iloc[-1]
    plt.axvspan(
        df_plot["date"].iloc[start_idx],
        df_plot["date"].iloc[-1],
        color=regime_colors.get(last_regime, "lightgray"),
        alpha=0.18,
    )

    legend_handles = [
        plt.Line2D([0], [0], color="black", lw=2.5, label="Market A/D Line (normalized)"),
        mpatches.Patch(facecolor=regime_colors["low"], edgecolor="none", alpha=0.18, label="Low"),
        mpatches.Patch(facecolor=regime_colors["normal"], edgecolor="none", alpha=0.18, label="Normal"),
        mpatches.Patch(facecolor=regime_colors["high"], edgecolor="none", alpha=0.18, label="High"),
        mpatches.Patch(facecolor=regime_colors["extreme"], edgecolor="none", alpha=0.18, label="Extreme"),
    ]

    plt.legend(handles=legend_handles, loc="upper left")
    plt.title("Market Breadth with Volatility Regime Shading")
    plt.xlabel("")
    plt.ylabel("")
    plt.tight_layout()
    plt.show()
