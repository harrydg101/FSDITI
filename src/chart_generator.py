"""
Chart generator for financial services data analysis.

Creates publication-quality bar charts and line charts, saved as PNG images.
Uses matplotlib with a clean, professional style.
"""

import os
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend (no display needed)
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd
import numpy as np


# ---------------------------------------------------------------------------
# Colour palette - professional and consistent
# ---------------------------------------------------------------------------
GEOGRAPHY_COLOURS = {
    "United Kingdom": "#1f4e79",
    "England": "#2e75b6",
    "Scotland": "#548235",
    "Wales": "#c00000",
    "Northern Ireland": "#ed7d31",
    "North East": "#7030a0",
    "North West": "#00b0f0",
    "Yorkshire and The Humber": "#ffc000",
    "East Midlands": "#92d050",
    "West Midlands": "#ff6699",
    "East of England": "#00b050",
    "London": "#002060",
    "South East": "#bf8f00",
    "South West": "#4472c4",
}

SIC_COLOURS = {
    "64.1 - Monetary intermediation": "#1f4e79",
    "64.3 - Trusts, funds & similar entities": "#2e75b6",
    "64.9 - Other financial services": "#5b9bd5",
    "65.1 - Insurance": "#548235",
    "65.2 - Reinsurance": "#70ad47",
    "65.3 - Pension funding": "#a9d18e",
    "66.1 - Auxiliary to financial services": "#c00000",
    "66.2 - Auxiliary to insurance & pensions": "#ff6666",
    "66.3 - Fund management": "#ff9999",
    "69.1 - Legal activities": "#ed7d31",
    "69.2 - Accounting & tax consultancy": "#ffc000",
    "70.2 - Management consultancy": "#7030a0",
    "Total - All Sectors": "#333333",
}

CHART_STYLE = {
    "figure.figsize": (12, 7),
    "figure.dpi": 150,
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "legend.fontsize": 9,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
}


def _apply_style():
    """Apply the consistent chart style."""
    plt.rcParams.update(CHART_STYLE)


def _get_colour(name, colour_map):
    """Get a colour for a name, falling back to a default palette."""
    if name in colour_map:
        return colour_map[name]
    # Fallback palette
    fallback = [
        "#4472c4", "#ed7d31", "#a5a5a5", "#ffc000", "#5b9bd5",
        "#70ad47", "#264478", "#9b57a0", "#636363", "#eb7e30",
    ]
    idx = hash(str(name)) % len(fallback)
    return fallback[idx]


def _format_value_axis(ax):
    """Format the y-axis to show numbers with comma separators."""
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: f"{x:,.0f}"))


def _save_chart(fig, output_path):
    """Save chart and close figure to free memory."""
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# NOMIS data charts
# ---------------------------------------------------------------------------

def plot_trend_by_geography(df, title, ylabel, output_path, countries_only=False):
    """
    Line chart: trend over time with one line per geography.

    Args:
        df: DataFrame with columns Year, Geography, Value
        title: Chart title
        ylabel: Y-axis label
        output_path: Where to save the PNG
        countries_only: If True, only plot UK countries (not regions)
    """
    _apply_style()

    if df.empty or "Year" not in df.columns:
        return

    country_names = {"United Kingdom", "England", "Scotland", "Wales", "Northern Ireland"}

    fig, ax = plt.subplots()

    geographies = df["Geography"].unique()
    if countries_only:
        geographies = [g for g in geographies if g in country_names]

    for geo in sorted(geographies):
        geo_data = df[df["Geography"] == geo].sort_values("Year")
        if geo_data.empty:
            continue
        colour = _get_colour(geo, GEOGRAPHY_COLOURS)
        ax.plot(
            geo_data["Year"], geo_data["Value"],
            marker="o", markersize=4, linewidth=2,
            label=geo, color=colour,
        )

    ax.set_title(title, fontweight="bold", pad=15)
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    _format_value_axis(ax)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.legend(loc="best", framealpha=0.9)

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


def plot_bar_by_geography(df, title, ylabel, output_path, year=None):
    """
    Bar chart: values by geography for a single year (defaults to latest).

    Args:
        df: DataFrame with columns Year, Geography, Value
        title: Chart title
        ylabel: Y-axis label
        output_path: Where to save the PNG
        year: Which year to plot (None = latest)
    """
    _apply_style()

    if df.empty or "Year" not in df.columns:
        return

    if year is None:
        year = df["Year"].max()

    year_data = df[df["Year"] == year].copy()
    if year_data.empty:
        return

    # Aggregate if there are multiple SIC groups
    plot_data = year_data.groupby("Geography", as_index=False)["Value"].sum()
    plot_data = plot_data.sort_values("Value", ascending=True)

    fig, ax = plt.subplots()

    colours = [_get_colour(g, GEOGRAPHY_COLOURS) for g in plot_data["Geography"]]
    bars = ax.barh(plot_data["Geography"], plot_data["Value"], color=colours)

    # Add value labels on bars
    for bar in bars:
        width = bar.get_width()
        ax.text(
            width + (plot_data["Value"].max() * 0.01),
            bar.get_y() + bar.get_height() / 2,
            f"{width:,.0f}",
            ha="left", va="center", fontsize=9,
        )

    ax.set_title(f"{title} ({int(year)})", fontweight="bold", pad=15)
    ax.set_xlabel(ylabel)
    _format_value_axis(ax)

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


def plot_yoy_change(df, title, output_path, year=None):
    """
    Bar chart: year-on-year percentage change by geography.

    Args:
        df: DataFrame with columns Year, Geography, YoY_Change_%
        title: Chart title
        output_path: Where to save the PNG
        year: Which year's change to show (None = latest)
    """
    _apply_style()

    if df.empty or "YoY_Change_%" not in df.columns:
        return

    if year is None:
        year = df["Year"].max()

    year_data = df[df["Year"] == year].copy()
    if year_data.empty:
        return

    # Average the YoY change across SIC groups per geography
    plot_data = year_data.groupby("Geography", as_index=False)["YoY_Change_%"].mean()
    plot_data = plot_data.sort_values("YoY_Change_%", ascending=True)
    plot_data = plot_data.dropna(subset=["YoY_Change_%"])

    if plot_data.empty:
        return

    fig, ax = plt.subplots()

    colours = ["#548235" if v >= 0 else "#c00000" for v in plot_data["YoY_Change_%"]]
    bars = ax.barh(plot_data["Geography"], plot_data["YoY_Change_%"], color=colours)

    # Add value labels
    for bar in bars:
        width = bar.get_width()
        ha = "left" if width >= 0 else "right"
        offset = 0.3 if width >= 0 else -0.3
        ax.text(
            width + offset,
            bar.get_y() + bar.get_height() / 2,
            f"{width:+.1f}%",
            ha=ha, va="center", fontsize=9,
        )

    ax.axvline(x=0, color="black", linewidth=0.8)
    prev_year = int(year) - 1
    ax.set_title(f"{title} ({prev_year} to {int(year)})", fontweight="bold", pad=15)
    ax.set_xlabel("Percentage Change (%)")

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


def plot_sector_breakdown(df, title, ylabel, output_path, year=None):
    """
    Grouped bar chart: breakdown by SIC sector for each geography.

    Args:
        df: DataFrame with columns Year, Geography, SIC_GROUP, Value
        title: Chart title
        ylabel: Y-axis label
        output_path: Where to save the PNG
        year: Which year to plot (None = latest)
    """
    _apply_style()

    if df.empty or "SIC_GROUP" not in df.columns:
        return

    if year is None:
        year = df["Year"].max()

    year_data = df[(df["Year"] == year) & (df["SIC_GROUP"] != "Total - All Sectors")].copy()
    if year_data.empty:
        return

    # Create pivot: geography x SIC group
    pivot = year_data.pivot_table(
        values="Value", index="Geography", columns="SIC_GROUP", aggfunc="sum"
    ).fillna(0)

    if pivot.empty:
        return

    fig, ax = plt.subplots(figsize=(14, 8))

    n_groups = len(pivot.index)
    n_sectors = len(pivot.columns)
    bar_width = 0.8 / max(n_sectors, 1)
    x = np.arange(n_groups)

    for i, sector in enumerate(pivot.columns):
        offset = (i - n_sectors / 2 + 0.5) * bar_width
        colour = _get_colour(sector, SIC_COLOURS)
        ax.bar(x + offset, pivot[sector], bar_width, label=sector, color=colour)

    ax.set_title(f"{title} ({int(year)})", fontweight="bold", pad=15)
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(pivot.index, rotation=45, ha="right")
    _format_value_axis(ax)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


def plot_trend_by_sector(df, title, ylabel, output_path, geography="United Kingdom"):
    """
    Line chart: trend over time with one line per SIC sector for a single geography.

    Args:
        df: DataFrame with columns Year, Geography, SIC_GROUP, Value
        title: Chart title
        ylabel: Y-axis label
        output_path: Where to save the PNG
        geography: Which geography to plot
    """
    _apply_style()

    if df.empty or "SIC_GROUP" not in df.columns:
        return

    geo_data = df[(df["Geography"] == geography) & (df["SIC_GROUP"] != "Total - All Sectors")]
    if geo_data.empty:
        return

    fig, ax = plt.subplots()

    for sector in sorted(geo_data["SIC_GROUP"].unique()):
        sector_data = geo_data[geo_data["SIC_GROUP"] == sector].sort_values("Year")
        colour = _get_colour(sector, SIC_COLOURS)
        ax.plot(
            sector_data["Year"], sector_data["Value"],
            marker="o", markersize=4, linewidth=2,
            label=sector, color=colour,
        )

    ax.set_title(f"{title} - {geography}", fontweight="bold", pad=15)
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    _format_value_axis(ax)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.legend(loc="best", fontsize=8, framealpha=0.9)

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


# ---------------------------------------------------------------------------
# Manual data charts
# ---------------------------------------------------------------------------

def plot_manual_line_chart(df, title, output_path):
    """
    Line chart for manually uploaded data.

    Expects a DataFrame with columns: Geography, Year, Value.
    """
    _apply_style()

    if df.empty:
        return

    fig, ax = plt.subplots()

    if "Geography" in df.columns:
        for geo in sorted(df["Geography"].unique()):
            geo_data = df[df["Geography"] == geo].sort_values("Year")
            colour = _get_colour(geo, GEOGRAPHY_COLOURS)
            ax.plot(
                geo_data["Year"], geo_data["Value"],
                marker="o", markersize=4, linewidth=2,
                label=geo, color=colour,
            )
        ax.legend(loc="best", framealpha=0.9)
    else:
        df_sorted = df.sort_values("Year")
        ax.plot(df_sorted["Year"], df_sorted["Value"], marker="o", linewidth=2, color="#1f4e79")

    ax.set_title(title, fontweight="bold", pad=15)
    ax.set_xlabel("Year")
    ax.set_ylabel("Value")
    _format_value_axis(ax)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


def plot_manual_bar_chart(df, title, output_path):
    """
    Bar chart for manually uploaded data (latest year).

    Expects a DataFrame with columns: Geography, Year, Value.
    """
    _apply_style()

    if df.empty:
        return

    if "Year" in df.columns:
        latest = df["Year"].max()
        plot_data = df[df["Year"] == latest]
    else:
        plot_data = df

    if "Geography" not in plot_data.columns:
        return

    agg = plot_data.groupby("Geography", as_index=False)["Value"].sum()
    agg = agg.sort_values("Value", ascending=True)

    fig, ax = plt.subplots()

    colours = [_get_colour(g, GEOGRAPHY_COLOURS) for g in agg["Geography"]]
    ax.barh(agg["Geography"], agg["Value"], color=colours)

    ax.set_title(title, fontweight="bold", pad=15)
    ax.set_xlabel("Value")
    _format_value_axis(ax)

    _save_chart(fig, output_path)
    print(f"  Chart saved: {os.path.basename(output_path)}")


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def generate_nomis_charts(processed_data, dataset_label, output_dir):
    """
    Generate all charts for a processed NOMIS dataset.

    Args:
        processed_data: dict from data_processor.process_nomis_dataset()
        dataset_label: e.g. "BRES Employment", "IDBR Local Units"
        output_dir: path to output/charts/
    """
    os.makedirs(output_dir, exist_ok=True)
    combined = processed_data.get("combined", pd.DataFrame())
    grouped = processed_data.get("grouped", pd.DataFrame())

    if combined.empty and grouped.empty:
        print(f"  No data available for {dataset_label} charts")
        return

    # Clean up the label for filenames
    safe_label = dataset_label.lower().replace(" ", "_").replace("/", "_")

    # Use the totals (all sectors combined) for geography comparisons
    totals = combined[combined["SIC_GROUP"] == "Total - All Sectors"] if "SIC_GROUP" in combined.columns else combined

    # 1. Trend by geography (countries only) - line chart
    if not totals.empty:
        plot_trend_by_geography(
            totals,
            f"{dataset_label} - Financial Services Trend by Country",
            dataset_label,
            os.path.join(output_dir, f"{safe_label}_trend_countries.png"),
            countries_only=True,
        )

    # 2. Trend by geography (all regions) - line chart
    if not totals.empty:
        plot_trend_by_geography(
            totals,
            f"{dataset_label} - Financial Services Trend by Region",
            dataset_label,
            os.path.join(output_dir, f"{safe_label}_trend_regions.png"),
            countries_only=False,
        )

    # 3. Bar chart by geography (latest year)
    if not totals.empty:
        plot_bar_by_geography(
            totals,
            f"{dataset_label} - Financial Services",
            dataset_label,
            os.path.join(output_dir, f"{safe_label}_bar_geography.png"),
        )

    # 4. Year-on-year change
    if not totals.empty and "YoY_Change_%" in totals.columns:
        plot_yoy_change(
            totals,
            f"{dataset_label} - Year-on-Year Change",
            os.path.join(output_dir, f"{safe_label}_yoy_change.png"),
        )

    # 5. Sector breakdown by geography
    if not grouped.empty and "SIC_GROUP" in grouped.columns:
        plot_sector_breakdown(
            grouped,
            f"{dataset_label} - Sector Breakdown",
            dataset_label,
            os.path.join(output_dir, f"{safe_label}_sector_breakdown.png"),
        )

    # 6. Sector trend for UK
    if not grouped.empty and "SIC_GROUP" in grouped.columns:
        plot_trend_by_sector(
            grouped,
            f"{dataset_label} - Sector Trends",
            dataset_label,
            os.path.join(output_dir, f"{safe_label}_sector_trends_uk.png"),
            geography="United Kingdom",
        )


def generate_manual_charts(manual_datasets, output_dir):
    """
    Generate charts for manually uploaded spreadsheets.

    Args:
        manual_datasets: dict of {filename: prepared_data} from manual_data_loader
        output_dir: path to output/charts/
    """
    os.makedirs(output_dir, exist_ok=True)

    for filename, prepared in manual_datasets.items():
        if not prepared.get("chart_ready", False):
            print(f"  Skipping {filename} - could not auto-detect chart structure")
            continue

        long_df = prepared["long_format"]
        safe_name = os.path.splitext(filename)[0].replace(" ", "_").lower()
        title = os.path.splitext(filename)[0].replace("_", " ").title()

        # Line chart (trend)
        plot_manual_line_chart(
            long_df,
            f"{title} - Trend",
            os.path.join(output_dir, f"manual_{safe_name}_trend.png"),
        )

        # Bar chart (latest year)
        if "Geography" in long_df.columns:
            plot_manual_bar_chart(
                long_df,
                f"{title} - Latest Year",
                os.path.join(output_dir, f"manual_{safe_name}_bar.png"),
            )
