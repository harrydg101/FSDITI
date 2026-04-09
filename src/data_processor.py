"""
Data processor for cleaning NOMIS data and calculating analytical metrics.

Handles:
- Cleaning and standardising raw NOMIS API output
- Year-on-year percentage change calculations
- Aggregation by SIC group and geography
- Summary table creation
"""

import pandas as pd


def clean_nomis_data(df, dataset_label):
    """
    Clean and standardise a raw NOMIS CSV DataFrame.

    Renames columns to friendly names and keeps only the columns we need.
    """
    if df.empty:
        return df

    # NOMIS CSV columns typically include:
    # DATE, DATE_NAME, GEOGRAPHY_CODE, GEOGRAPHY_NAME, GEOGRAPHY_TYPE,
    # INDUSTRY_CODE, INDUSTRY_NAME, and then measure-specific columns
    # plus OBS_VALUE for the actual value.

    # Build a mapping of the columns we want to keep/rename
    rename_map = {}
    keep_cols = []

    # Time / year
    if "DATE_NAME" in df.columns:
        rename_map["DATE_NAME"] = "Year"
        keep_cols.append("DATE_NAME")
    elif "DATE" in df.columns:
        rename_map["DATE"] = "Year"
        keep_cols.append("DATE")

    # Geography
    if "GEOGRAPHY_NAME" in df.columns:
        rename_map["GEOGRAPHY_NAME"] = "Geography"
        keep_cols.append("GEOGRAPHY_NAME")
    if "GEOGRAPHY_CODE" in df.columns:
        rename_map["GEOGRAPHY_CODE"] = "Geography_Code"
        keep_cols.append("GEOGRAPHY_CODE")

    # Industry
    if "INDUSTRY_NAME" in df.columns:
        rename_map["INDUSTRY_NAME"] = "Industry"
        keep_cols.append("INDUSTRY_NAME")
    if "INDUSTRY_CODE" in df.columns:
        keep_cols.append("INDUSTRY_CODE")

    # SIC group (added by nomis_client)
    if "SIC_GROUP" in df.columns:
        keep_cols.append("SIC_GROUP")

    # Value
    if "OBS_VALUE" in df.columns:
        rename_map["OBS_VALUE"] = "Value"
        keep_cols.append("OBS_VALUE")

    # Filter to just the columns we need
    available = [c for c in keep_cols if c in df.columns]
    cleaned = df[available].copy()
    cleaned.rename(columns=rename_map, inplace=True)

    # Convert Year to numeric where possible
    if "Year" in cleaned.columns:
        cleaned["Year"] = pd.to_numeric(cleaned["Year"], errors="coerce")

    # Convert Value to numeric
    if "Value" in cleaned.columns:
        cleaned["Value"] = pd.to_numeric(cleaned["Value"], errors="coerce")

    # Add a label for the data source
    cleaned["Source"] = dataset_label

    # Drop rows with missing values
    cleaned.dropna(subset=["Value"], inplace=True)

    return cleaned


def aggregate_by_sic_group(df):
    """
    Aggregate 5-digit SIC data up to the SIC group level.

    Groups by Year, Geography, and SIC_GROUP, summing the values.
    """
    if df.empty or "SIC_GROUP" not in df.columns:
        return df

    group_cols = ["Year", "Geography", "SIC_GROUP", "Source"]
    group_cols = [c for c in group_cols if c in df.columns]

    aggregated = (
        df.groupby(group_cols, as_index=False)["Value"]
        .sum()
    )
    return aggregated


def aggregate_total_financial_services(df):
    """
    Create a 'Total Financial Services' row by summing all SIC groups
    for each Year and Geography combination.
    """
    if df.empty:
        return df

    group_cols = ["Year", "Geography", "Source"]
    group_cols = [c for c in group_cols if c in df.columns]

    totals = df.groupby(group_cols, as_index=False)["Value"].sum()
    totals["SIC_GROUP"] = "Total - All Sectors"
    return totals


def calculate_year_on_year_change(df, group_cols=None):
    """
    Calculate year-on-year percentage change for each group.

    Returns the original DataFrame with an added 'YoY_Change_%' column.
    """
    if df.empty or "Year" not in df.columns or "Value" not in df.columns:
        return df

    if group_cols is None:
        group_cols = ["Geography", "SIC_GROUP"]
    group_cols = [c for c in group_cols if c in df.columns]

    df = df.sort_values(group_cols + ["Year"])

    if group_cols:
        df["YoY_Change_%"] = (
            df.groupby(group_cols)["Value"]
            .pct_change() * 100
        )
    else:
        df["YoY_Change_%"] = df["Value"].pct_change() * 100

    return df


def create_pivot_table(df, values="Value", index="Year", columns="Geography"):
    """
    Create a pivot table from the data.

    Useful for creating summary tables showing values across years and
    geographies.
    """
    if df.empty:
        return df

    # Check all required columns exist
    for col in [values, index, columns]:
        if col not in df.columns:
            return pd.DataFrame()

    pivot = df.pivot_table(
        values=values,
        index=index,
        columns=columns,
        aggfunc="sum",
    )
    return pivot


def create_summary_by_geography(df):
    """
    Create a summary table: one row per geography, showing latest year
    value and year-on-year change.
    """
    if df.empty or "Year" not in df.columns:
        return pd.DataFrame()

    latest_year = df["Year"].max()
    prev_year = latest_year - 1

    latest = df[df["Year"] == latest_year].copy()
    previous = df[df["Year"] == prev_year].copy()

    if latest.empty:
        return pd.DataFrame()

    group_cols = ["Geography"]
    if "SIC_GROUP" in df.columns:
        group_cols.append("SIC_GROUP")

    latest_agg = latest.groupby(group_cols, as_index=False)["Value"].sum()
    latest_agg.rename(columns={"Value": f"Value ({int(latest_year)})"}, inplace=True)

    if not previous.empty:
        prev_agg = previous.groupby(group_cols, as_index=False)["Value"].sum()
        prev_agg.rename(columns={"Value": f"Value ({int(prev_year)})"}, inplace=True)

        summary = latest_agg.merge(prev_agg, on=group_cols, how="left")
        val_latest = f"Value ({int(latest_year)})"
        val_prev = f"Value ({int(prev_year)})"
        summary["Change (%)"] = (
            (summary[val_latest] - summary[val_prev]) / summary[val_prev] * 100
        ).round(1)
    else:
        summary = latest_agg

    return summary


def process_nomis_dataset(df, dataset_label):
    """
    Full processing pipeline for a single NOMIS dataset.

    1. Clean the raw data
    2. Aggregate to SIC group level
    3. Calculate year-on-year changes
    4. Create totals

    Returns a dict with different views of the data.
    """
    cleaned = clean_nomis_data(df, dataset_label)
    if cleaned.empty:
        return {"cleaned": cleaned, "grouped": cleaned, "totals": cleaned, "summary": cleaned}

    grouped = aggregate_by_sic_group(cleaned)
    totals = aggregate_total_financial_services(grouped)

    # Combine grouped and totals
    combined = pd.concat([grouped, totals], ignore_index=True)
    combined = calculate_year_on_year_change(combined)

    summary = create_summary_by_geography(combined)

    return {
        "cleaned": cleaned,
        "grouped": grouped,
        "totals": totals,
        "combined": combined,
        "summary": summary,
    }
