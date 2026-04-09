"""
NOMIS API client for fetching financial services data.

Connects to the NOMIS API (nomisweb.co.uk) and downloads data from:
- BRES (Business Register and Employment Survey) - employment figures
- IDBR (Interdepartmental Business Register) - business/enterprise counts
"""

import io
import time
import requests
import pandas as pd


# ---------------------------------------------------------------------------
# Dataset IDs on the NOMIS API
# ---------------------------------------------------------------------------
BRES_DATASET = "NM_189_1"     # BRES open access (employment by SIC2007)
IDBR_LU_DATASET = "NM_141_1"  # IDBR local units (workplaces)
IDBR_ENT_DATASET = "NM_142_1" # IDBR enterprises (businesses)

# ---------------------------------------------------------------------------
# Geography codes (verified from NOMIS API)
# ---------------------------------------------------------------------------
# TYPE499 = UK countries
COUNTRY_CODES = {
    2092957697: "United Kingdom",
    2092957699: "England",
    2092957700: "Wales",
    2092957701: "Scotland",
    2092957702: "Northern Ireland",
}

# TYPE480 = Government Office Regions
REGION_CODES = {
    2013265921: "North East",
    2013265922: "North West",
    2013265923: "Yorkshire and The Humber",
    2013265924: "East Midlands",
    2013265925: "West Midlands",
    2013265926: "East of England",
    2013265927: "London",
    2013265928: "South East",
    2013265929: "South West",
}

# ---------------------------------------------------------------------------
# SIC group-level codes (verified from NOMIS API)
# These are pre-aggregated group/division level codes that the NOMIS API
# uses internally. Using these means the API returns totals for each group
# rather than individual 5-digit sub-classes.
# The same numeric IDs are used across BRES, IDBR LU, and IDBR ENT datasets.
# ---------------------------------------------------------------------------
SIC_NOMIS_CODES = {
    "64.1": {"nomis_id": 142606977, "label": "64.1 - Monetary intermediation"},
    "64.3": {"nomis_id": 142606979, "label": "64.3 - Trusts, funds & similar entities"},
    "64.9": {"nomis_id": 142606985, "label": "64.9 - Other financial services"},
    "65":   {"nomis_id": 146800705, "label": "65 - Insurance, reinsurance & pension funding"},
    "66":   {"nomis_id": 146800706, "label": "66 - Auxiliary to financial services & insurance"},
    "69.1": {"nomis_id": 142607027, "label": "69.1 - Legal activities"},
    "69.2": {"nomis_id": 142607028, "label": "69.2 - Accounting & tax consultancy"},
    "70.2": {"nomis_id": 142607038, "label": "70.2 - Management consultancy"},
}


def _build_geography_param(config):
    """Build the geography parameter string from config settings."""
    geo_codes = []
    if config["geography"].get("countries", True):
        geo_codes.extend(str(c) for c in COUNTRY_CODES)
    if config["geography"].get("regions", True):
        geo_codes.extend(str(c) for c in REGION_CODES)
    return ",".join(geo_codes)


def _discover_available_years(dataset_id, base_url, api_key=""):
    """Query the NOMIS API to find which years are available for a dataset."""
    url = f"{base_url}/dataset/{dataset_id}/time.def.sdmx.json"
    params = {}
    if api_key:
        params["uid"] = api_key

    try:
        resp = _api_get(url, params)
        data = resp.json()
        codelists = data["structure"]["codelists"]["codelist"]
        years = []
        for code in codelists[0].get("code", []):
            try:
                year = int(code["value"])
                years.append(year)
            except (ValueError, TypeError):
                pass
        return sorted(years)
    except Exception:
        # Fallback: use a reasonable range
        from datetime import datetime
        current_year = datetime.now().year
        return list(range(current_year - 15, current_year + 1))


def _build_time_param(num_years, available_years):
    """
    Build a time parameter using actual year numbers.

    The NOMIS API works more reliably with explicit year numbers
    than with relative keywords like 'latestMINUS'.
    """
    if not available_years:
        return "latest"
    selected = available_years[-num_years:]  # Take the last N years
    return ",".join(str(y) for y in selected)


def _build_industry_param(config):
    """
    Build the industry parameter from config SIC codes.

    Maps user-facing SIC codes (like "64.1", "65") to the NOMIS internal
    numeric IDs. Also builds a lookup dict for labelling the results.

    Returns (industry_param_string, {nomis_id_str: label})
    """
    sic_codes = config.get("sic_codes", list(SIC_NOMIS_CODES.keys()))
    nomis_ids = []
    id_to_label = {}

    for code in sic_codes:
        code_str = str(code)
        if code_str in SIC_NOMIS_CODES:
            info = SIC_NOMIS_CODES[code_str]
            nomis_id = str(info["nomis_id"])
            nomis_ids.append(nomis_id)
            id_to_label[nomis_id] = info["label"]
        else:
            print(f"  Warning: SIC code '{code_str}' not recognised - skipping")
            print(f"  Valid codes: {', '.join(SIC_NOMIS_CODES.keys())}")

    return ",".join(nomis_ids), id_to_label


def _api_get(url, params=None, retries=3):
    """Make a GET request to the NOMIS API with retry logic."""
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=60)
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException as exc:
            if attempt < retries - 1:
                wait = 2 ** (attempt + 1)
                print(f"  Connection issue, retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise ConnectionError(
                    f"Could not connect to NOMIS after {retries} attempts.\n"
                    f"Please check your internet connection.\n"
                    f"Error: {exc}"
                ) from exc


def _fetch_dataset_csv(dataset_id, config, extra_params=None):
    """
    Fetch a dataset from NOMIS as CSV and return a pandas DataFrame.
    """
    base = config["nomis"].get("base_url", "https://www.nomisweb.co.uk/api/v01")
    api_key = config["nomis"].get("api_key", "")
    num_years = config.get("years", 10)

    # Build industry parameter from config SIC codes
    industry_param, id_to_label = _build_industry_param(config)

    if not industry_param:
        print(f"  Warning: No valid SIC codes found in config")
        return pd.DataFrame()

    # Discover available years and select the most recent N
    print(f"  Checking available years...")
    available_years = _discover_available_years(dataset_id, base, api_key)
    time_param = _build_time_param(num_years, available_years)

    # Build query parameters
    params = {
        "geography": _build_geography_param(config),
        "industry": industry_param,
        "time": time_param,
        "measures": "20100",  # Value (count)
    }

    if extra_params:
        params.update(extra_params)

    if api_key:
        params["uid"] = api_key

    url = f"{base}/dataset/{dataset_id}.data.csv"
    print(f"  Downloading data from NOMIS...")
    resp = _api_get(url, params)

    # Parse CSV response
    df = pd.read_csv(io.StringIO(resp.text))

    if df.empty:
        print(f"  Warning: No data returned for dataset {dataset_id}")
        return df

    # Add the SIC group label for easier analysis.
    # The INDUSTRY column contains the NOMIS numeric ID (e.g. 142606977)
    # which matches our id_to_label mapping.
    if "INDUSTRY" in df.columns:
        df["SIC_GROUP"] = (
            df["INDUSTRY"]
            .astype(str)
            .map(id_to_label)
            .fillna("Other")
        )

    return df


def fetch_bres_data(config):
    """
    Fetch BRES (employment) data from NOMIS.

    Returns a pandas DataFrame with employment figures by geography,
    industry, and year.
    """
    print("\n--- Fetching BRES (Employment) Data ---")
    extra_params = {
        "employment_status": "4",  # 4 = Employment (total)
        "measure": "1",            # 1 = Count (not industry percentage)
    }
    df = _fetch_dataset_csv(BRES_DATASET, config, extra_params=extra_params)

    if not df.empty:
        print(f"  Received {len(df):,} rows of BRES data")

    return df


def fetch_idbr_local_units(config):
    """
    Fetch IDBR local units (workplaces) data from NOMIS.

    Returns a pandas DataFrame with workplace counts by geography,
    industry, and year.
    """
    print("\n--- Fetching IDBR Local Units (Workplaces) Data ---")
    extra_params = {
        "employment_sizeband": "0",  # 0 = Total (all size bands)
        "legal_status": "0",         # 0 = Total (all legal statuses)
    }
    df = _fetch_dataset_csv(IDBR_LU_DATASET, config, extra_params=extra_params)

    if not df.empty:
        print(f"  Received {len(df):,} rows of IDBR local unit data")

    return df


def fetch_idbr_enterprises(config):
    """
    Fetch IDBR enterprises (businesses) data from NOMIS.

    Returns a pandas DataFrame with enterprise counts by geography,
    industry, and year.
    """
    print("\n--- Fetching IDBR Enterprises (Businesses) Data ---")
    extra_params = {
        "employment_sizeband": "0",  # 0 = Total (all size bands)
        "legal_status": "0",         # 0 = Total (all legal statuses)
    }
    df = _fetch_dataset_csv(IDBR_ENT_DATASET, config, extra_params=extra_params)

    if not df.empty:
        print(f"  Received {len(df):,} rows of IDBR enterprise data")

    return df


def build_geography_lookup():
    """Return a combined lookup of all geography codes to names."""
    lookup = {}
    lookup.update(COUNTRY_CODES)
    lookup.update(REGION_CODES)
    return lookup
