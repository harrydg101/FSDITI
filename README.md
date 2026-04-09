# Financial Services Data Analysis Tool

This tool automatically downloads financial services data from the NOMIS API and generates charts and summary tables for your analytical overview.

## What It Does

1. **Fetches data** from NOMIS (nomisweb.co.uk) for:
   - BRES - employment figures by industry
   - IDBR - business/enterprise counts by industry
2. **Loads spreadsheets** you've manually downloaded from other sources (ONS, etc.)
3. **Generates charts** - bar charts, line charts, year-on-year percentage changes
4. **Exports summary tables** to Excel with calculated metrics
5. **Saves everything** to the `output/` folder

## One-Time Setup

You only need to do these steps once.

### Step 1: Install Python

If you don't have Python installed:

1. Go to https://www.python.org/downloads/
2. Click the big yellow "Download Python" button
3. Run the installer
4. **IMPORTANT: Tick the box that says "Add Python to PATH"** before clicking Install
5. Click "Install Now"

### Step 2: Open a Terminal / Command Prompt

- **Windows**: Press the Windows key, type `cmd`, and press Enter
- **Mac**: Press Cmd+Space, type `Terminal`, and press Enter

### Step 3: Navigate to This Folder

In the terminal, type:

```
cd path/to/FSDITI
```

Replace `path/to/FSDITI` with the actual location of this folder on your computer. For example:

```
cd C:\Users\YourName\Documents\FSDITI
```

### Step 4: Install Dependencies

In the terminal, type:

```
pip install -r requirements.txt
```

Wait for it to finish. You should see "Successfully installed..." messages.

### Step 5: Get a NOMIS API Key

1. Go to https://www.nomisweb.co.uk/myaccount/userjoin.asp
2. Register for a free account
3. Once logged in, find your API key in your account settings
4. Open `config.yaml` in any text editor (e.g. Notepad)
5. Paste your API key between the quotes on the `api_key` line:
   ```
   api_key: "your-key-here"
   ```
6. Save the file

## How to Run

Every time you want to update your data and charts:

1. Open a terminal / command prompt
2. Navigate to the FSDITI folder (see Step 3 above)
3. Type:

```
python run_analysis.py
```

4. Wait for it to finish (usually takes 30-60 seconds)
5. Open the `output/` folder to see your results:
   - `output/charts/` - PNG chart images you can paste into documents
   - `output/data/` - CSV and Excel files with the processed data

## Adding Manual Data (ONS, Exports Statistics Scotland, etc.)

For data from sources other than NOMIS:

1. Download the spreadsheet from the source website as you normally would
2. Save it as a `.csv` or `.xlsx` file
3. Drop it into the `manual_data/` folder
4. Run the tool again (`python run_analysis.py`)

The tool will try to automatically detect the structure of your spreadsheet and create charts from it. It works best when the spreadsheet has:
- A column for geography/region names
- Year columns (e.g. 2015, 2016, 2017) or a "Year" column
- Numeric values

See `manual_data/README.md` for more details.

## Changing Settings

Open `config.yaml` in any text editor to change:

- **Which datasets to fetch** - set `bres: true/false` and `idbr: true/false`
- **SIC codes** - add or remove industry codes from the list
- **How many years** - change the `years` number
- **Geography** - enable/disable countries and regions

The file has comments explaining each setting.

## Charts Generated

For each NOMIS dataset, the tool creates:

| Chart | What It Shows |
|-------|---------------|
| `*_trend_countries.png` | Line chart - trend over time for UK countries |
| `*_trend_regions.png` | Line chart - trend over time for all regions |
| `*_bar_geography.png` | Bar chart - values by region (latest year) |
| `*_yoy_change.png` | Bar chart - year-on-year percentage change |
| `*_sector_breakdown.png` | Grouped bars - breakdown by SIC sector |
| `*_sector_trends_uk.png` | Line chart - sector trends for UK total |

## Troubleshooting

**"Could not connect to NOMIS"**
- Check your internet connection
- NOMIS may be temporarily down - try again in a few minutes

**"No matching SIC codes found"**
- Check that your API key is correctly entered in config.yaml
- The SIC codes in config.yaml may not match what's available in the dataset

**"pip is not recognized"**
- Python may not be on your PATH. Reinstall Python and make sure to tick "Add Python to PATH"

**"ModuleNotFoundError: No module named 'requests'"**
- Run `pip install -r requirements.txt` to install the dependencies

**Charts look empty or have no data**
- Some data may not be available for all regions (e.g. BRES doesn't cover Northern Ireland)
- Check the CSV files in `output/data/` to see what data was actually downloaded
