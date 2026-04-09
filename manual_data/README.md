# Manual Data Folder

Drop your manually downloaded spreadsheets here and they will be automatically
processed when you run the analysis tool.

## Supported file types

- `.csv` files
- `.xlsx` files (Excel)
- `.xls` files (older Excel)

## How it works

1. Download a spreadsheet from ONS, Exports Statistics Scotland, or any other source
2. Save or copy the file into this folder
3. Run `python run_analysis.py` from the main FSDITI folder
4. Charts will be generated in `output/charts/` with a `manual_` prefix

## Tips for best results

The tool works best when your spreadsheet has:

- **A geography column** with names like "England", "Scotland", "Wales",
  "Northern Ireland", "London", "United Kingdom", etc.
- **Year columns** as headers (e.g. 2015, 2016, 2017, ...) OR a column
  called "Year" with year values
- **Numeric values** in the data cells

## Example formats that work well

**Wide format (years as columns):**

| Region | 2019 | 2020 | 2021 | 2022 |
|--------|------|------|------|------|
| England | 1234 | 1256 | 1300 | 1345 |
| Scotland | 456 | 460 | 470 | 480 |

**Long format (year as a row value):**

| Region | Year | Value |
|--------|------|-------|
| England | 2019 | 1234 |
| England | 2020 | 1256 |
| Scotland | 2019 | 456 |
| Scotland | 2020 | 460 |
