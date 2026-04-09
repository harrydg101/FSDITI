"""
Manual data loader for spreadsheets downloaded from non-NOMIS sources.

Loads .csv and .xlsx files that the user drops into the manual_data/ folder
and prepares them for charting alongside the NOMIS data.
"""

import os
import pandas as pd


def load_manual_files(folder_path):
    """
    Scan a folder for .csv and .xlsx files and load each into a DataFrame.

    Returns a dict of {filename: DataFrame}.
    Skips README files and hidden files.
    """
    if not os.path.isdir(folder_path):
        print(f"  Manual data folder '{folder_path}' not found - skipping.")
        return {}

    loaded = {}
    supported_extensions = (".csv", ".xlsx", ".xls")

    for filename in sorted(os.listdir(folder_path)):
        # Skip non-data files
        if filename.startswith(".") or filename.startswith("~"):
            continue
        if filename.lower() == "readme.md":
            continue

        filepath = os.path.join(folder_path, filename)
        if not os.path.isfile(filepath):
            continue

        ext = os.path.splitext(filename)[1].lower()
        if ext not in supported_extensions:
            continue

        try:
            if ext == ".csv":
                df = _load_csv(filepath)
            else:
                df = _load_excel(filepath)

            if df is not None and not df.empty:
                loaded[filename] = df
                print(f"  Loaded: {filename} ({len(df):,} rows, {len(df.columns)} columns)")
            else:
                print(f"  Skipped: {filename} (empty file)")

        except Exception as exc:
            print(f"  Could not load: {filename} - {exc}")

    return loaded


def _load_csv(filepath):
    """Load a CSV file, trying common encodings."""
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            df = pd.read_csv(filepath, encoding=encoding)
            return df
        except UnicodeDecodeError:
            continue
        except Exception:
            raise
    return None


def _load_excel(filepath):
    """Load an Excel file, reading the first sheet."""
    try:
        df = pd.read_excel(filepath, sheet_name=0, engine="openpyxl")
        return df
    except Exception:
        # Try without specifying engine (for .xls files)
        df = pd.read_excel(filepath, sheet_name=0)
        return df


def detect_year_columns(df):
    """
    Try to identify which columns represent years.

    Returns a list of column names that look like years (e.g. 2015, 2016).
    """
    year_cols = []
    for col in df.columns:
        col_str = str(col).strip()
        try:
            val = int(float(col_str))
            if 1990 <= val <= 2050:
                year_cols.append(col)
        except (ValueError, TypeError):
            pass
    return year_cols


def detect_geography_column(df):
    """
    Try to identify which column contains geography/region names.

    Looks for columns with names like 'geography', 'region', 'country',
    'area', 'location', or columns containing known UK geography names.
    """
    geo_keywords = ["geography", "region", "country", "area", "location", "nation", "territory"]
    uk_places = {"england", "scotland", "wales", "northern ireland", "london",
                 "united kingdom", "north east", "north west", "south east",
                 "south west", "east midlands", "west midlands"}

    # First check column names
    for col in df.columns:
        col_lower = str(col).strip().lower()
        for keyword in geo_keywords:
            if keyword in col_lower:
                return col

    # Then check column contents for UK place names
    for col in df.columns:
        if df[col].dtype == object:
            values = set(str(v).strip().lower() for v in df[col].dropna().head(20))
            if values & uk_places:
                return col

    return None


def detect_value_column(df, exclude_cols=None):
    """
    Try to identify which column contains the main numeric values.

    Returns the column name of the most likely value column.
    """
    exclude = set(exclude_cols or [])
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    candidates = [c for c in numeric_cols if c not in exclude]

    if not candidates:
        return None

    # Prefer columns with names suggesting values
    value_keywords = ["value", "count", "total", "number", "employment", "amount"]
    for col in candidates:
        col_lower = str(col).strip().lower()
        for keyword in value_keywords:
            if keyword in col_lower:
                return col

    # Fall back to first numeric column
    return candidates[0]


def prepare_manual_data(filename, df):
    """
    Attempt to standardise a manually-loaded DataFrame into a format
    suitable for charting.

    Tries to detect: year columns, geography column, and value columns.
    Returns a dict with the detected structure and a long-format DataFrame,
    or None if the structure can't be determined.
    """
    year_cols = detect_year_columns(df)
    geo_col = detect_geography_column(df)

    result = {
        "filename": filename,
        "original": df,
        "year_columns": year_cols,
        "geography_column": geo_col,
        "long_format": None,
        "chart_ready": False,
    }

    # Case 1: Wide format with year columns (common in ONS downloads)
    # e.g. columns = [Region, 2015, 2016, 2017, ...]
    if year_cols and geo_col:
        id_vars = [c for c in df.columns if c not in year_cols]
        try:
            long_df = pd.melt(
                df,
                id_vars=id_vars,
                value_vars=year_cols,
                var_name="Year",
                value_name="Value",
            )
            long_df["Year"] = pd.to_numeric(long_df["Year"], errors="coerce")
            long_df["Value"] = pd.to_numeric(long_df["Value"], errors="coerce")
            long_df.dropna(subset=["Value"], inplace=True)
            long_df.rename(columns={geo_col: "Geography"}, inplace=True)

            result["long_format"] = long_df
            result["chart_ready"] = True
        except Exception:
            pass

    # Case 2: Long format already (Year column + value column)
    elif geo_col:
        year_col_name = None
        for col in df.columns:
            col_lower = str(col).strip().lower()
            if col_lower in ("year", "date", "time", "period"):
                year_col_name = col
                break

        value_col = detect_value_column(df, exclude_cols=[geo_col, year_col_name] if year_col_name else [geo_col])

        if year_col_name and value_col:
            try:
                long_df = df[[geo_col, year_col_name, value_col]].copy()
                long_df.columns = ["Geography", "Year", "Value"]
                long_df["Year"] = pd.to_numeric(long_df["Year"], errors="coerce")
                long_df["Value"] = pd.to_numeric(long_df["Value"], errors="coerce")
                long_df.dropna(subset=["Value"], inplace=True)

                result["long_format"] = long_df
                result["chart_ready"] = True
            except Exception:
                pass

    return result
