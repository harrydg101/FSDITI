#!/usr/bin/env python3
"""
Financial Services Data Analysis Tool
======================================

Run this script to automatically:
  1. Fetch financial services data from the NOMIS API (BRES + IDBR)
  2. Load any manually uploaded spreadsheets from the manual_data/ folder
  3. Analyse the data (year-on-year changes, summaries)
  4. Generate charts and summary tables
  5. Save everything to the output/ folder

Usage:
    python run_analysis.py

All settings are in config.yaml - edit that file to change what data is fetched.
"""

import os
import sys
import yaml
import pandas as pd

# Make sure we can import from the src/ folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.nomis_client import fetch_bres_data, fetch_idbr_local_units, fetch_idbr_enterprises
from src.data_processor import process_nomis_dataset
from src.manual_data_loader import load_manual_files, prepare_manual_data
from src.chart_generator import generate_nomis_charts, generate_manual_charts


def load_config(config_path="config.yaml"):
    """Load the configuration file."""
    # Look for config.yaml in the same directory as this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(script_dir, config_path)

    if not os.path.exists(full_path):
        print(f"ERROR: Could not find '{config_path}'.")
        print(f"Make sure it is in the same folder as run_analysis.py")
        print(f"Expected location: {full_path}")
        sys.exit(1)

    with open(full_path, "r") as f:
        config = yaml.safe_load(f)

    return config


def ensure_output_dirs(script_dir):
    """Create the output directories if they don't exist."""
    for subdir in ["output/charts", "output/data"]:
        os.makedirs(os.path.join(script_dir, subdir), exist_ok=True)


def save_processed_data(processed, label, output_dir):
    """Save processed data to CSV and Excel files."""
    safe_label = label.lower().replace(" ", "_").replace("/", "_")

    # Save the combined data (grouped by SIC with YoY changes) as CSV
    combined = processed.get("combined", pd.DataFrame())
    if not combined.empty:
        csv_path = os.path.join(output_dir, f"{safe_label}_data.csv")
        combined.to_csv(csv_path, index=False)
        print(f"  Data saved: {os.path.basename(csv_path)}")

    # Save summary table as Excel
    summary = processed.get("summary", pd.DataFrame())
    if not summary.empty:
        xlsx_path = os.path.join(output_dir, f"{safe_label}_summary.xlsx")
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            summary.to_excel(writer, sheet_name="Summary", index=False)
            if not combined.empty:
                combined.to_excel(writer, sheet_name="Full Data", index=False)
        print(f"  Summary saved: {os.path.basename(xlsx_path)}")


def main():
    """Main entry point - runs the full analysis pipeline."""
    print()
    print("=" * 55)
    print("  Financial Services Data Analysis Tool")
    print("=" * 55)
    print()

    # Load configuration
    config = load_config()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ensure_output_dirs(script_dir)

    charts_dir = os.path.join(script_dir, "output", "charts")
    data_dir = os.path.join(script_dir, "output", "data")

    datasets_config = config.get("datasets", {})
    results_count = 0

    # -----------------------------------------------------------------------
    # Step 1: Fetch and process NOMIS data
    # -----------------------------------------------------------------------

    # BRES (Employment data)
    if datasets_config.get("bres", True):
        try:
            bres_raw = fetch_bres_data(config)
            if not bres_raw.empty:
                print("\n  Processing BRES data...")
                bres_processed = process_nomis_dataset(bres_raw, "BRES Employment")

                print("\n  Generating BRES charts...")
                generate_nomis_charts(bres_processed, "BRES Employment", charts_dir)

                save_processed_data(bres_processed, "bres_employment", data_dir)
                results_count += 1
            else:
                print("  No BRES data was returned.")
        except ConnectionError as e:
            print(f"\n  ERROR fetching BRES data: {e}")
        except Exception as e:
            print(f"\n  ERROR processing BRES data: {e}")

    # IDBR Local Units (Workplace counts)
    if datasets_config.get("idbr", True):
        try:
            idbr_lu_raw = fetch_idbr_local_units(config)
            if not idbr_lu_raw.empty:
                print("\n  Processing IDBR Local Units data...")
                idbr_lu_processed = process_nomis_dataset(idbr_lu_raw, "IDBR Local Units")

                print("\n  Generating IDBR Local Units charts...")
                generate_nomis_charts(idbr_lu_processed, "IDBR Local Units", charts_dir)

                save_processed_data(idbr_lu_processed, "idbr_local_units", data_dir)
                results_count += 1
            else:
                print("  No IDBR Local Units data was returned.")
        except ConnectionError as e:
            print(f"\n  ERROR fetching IDBR Local Units data: {e}")
        except Exception as e:
            print(f"\n  ERROR processing IDBR Local Units data: {e}")

        # IDBR Enterprises (Business counts)
        try:
            idbr_ent_raw = fetch_idbr_enterprises(config)
            if not idbr_ent_raw.empty:
                print("\n  Processing IDBR Enterprises data...")
                idbr_ent_processed = process_nomis_dataset(idbr_ent_raw, "IDBR Enterprises")

                print("\n  Generating IDBR Enterprises charts...")
                generate_nomis_charts(idbr_ent_processed, "IDBR Enterprises", charts_dir)

                save_processed_data(idbr_ent_processed, "idbr_enterprises", data_dir)
                results_count += 1
            else:
                print("  No IDBR Enterprises data was returned.")
        except ConnectionError as e:
            print(f"\n  ERROR fetching IDBR Enterprises data: {e}")
        except Exception as e:
            print(f"\n  ERROR processing IDBR Enterprises data: {e}")

    # -----------------------------------------------------------------------
    # Step 2: Load and process manual data
    # -----------------------------------------------------------------------

    manual_config = config.get("manual_sources", {})
    if manual_config.get("enabled", True):
        folder = manual_config.get("folder", "manual_data")
        folder_path = os.path.join(script_dir, folder)

        print("\n\n--- Loading Manual Data ---")
        manual_files = load_manual_files(folder_path)

        if manual_files:
            prepared = {}
            for filename, df in manual_files.items():
                result = prepare_manual_data(filename, df)
                if result:
                    prepared[filename] = result

            if prepared:
                print("\n  Generating manual data charts...")
                generate_manual_charts(prepared, charts_dir)

                # Save manual data summaries
                for filename, prep in prepared.items():
                    if prep.get("chart_ready") and prep.get("long_format") is not None:
                        safe_name = os.path.splitext(filename)[0].replace(" ", "_").lower()
                        csv_path = os.path.join(data_dir, f"manual_{safe_name}.csv")
                        prep["long_format"].to_csv(csv_path, index=False)
                        results_count += 1
        else:
            print("  No manual data files found.")
            print(f"  (Drop .csv or .xlsx files into the '{folder}/' folder to include them)")

    # -----------------------------------------------------------------------
    # Step 3: Print summary
    # -----------------------------------------------------------------------

    print("\n")
    print("=" * 55)
    print("  Analysis Complete!")
    print("=" * 55)

    if results_count > 0:
        print(f"\n  {results_count} dataset(s) processed successfully.")
        print(f"\n  Your results are in the 'output' folder:")
        print(f"    Charts:  output/charts/")
        print(f"    Data:    output/data/")
        print(f"\n  Open the output/charts/ folder to view your graphs.")
    else:
        print("\n  No data was processed.")
        print("  Please check:")
        print("    - Your internet connection (for NOMIS data)")
        print("    - Your API key in config.yaml")
        print("    - That at least one dataset is enabled in config.yaml")

    print()


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print(f"\nERROR: A required file was not found: {e}")
        print("Make sure you are running this script from the FSDITI folder.")
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
    except Exception as e:
        print(f"\nERROR: Something went wrong: {e}")
        print("\nIf this keeps happening, check:")
        print("  1. Your internet connection")
        print("  2. Your NOMIS API key in config.yaml")
        print("  3. That all dependencies are installed (pip install -r requirements.txt)")
