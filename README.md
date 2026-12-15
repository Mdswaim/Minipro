# Campus Canteen Transaction Analysis

Data cleaning, anomaly detection, and exploratory visualization for campus canteen transaction logs.

## Files

- **`canteen_analysis.py`** — Python script that loads the raw transaction log, standardizes messy fields, flags data-entry errors, separates normal days from high-footfall event days, and generates distribution plots.
- **`Canteen_Mystery_Dataset.csv`** — Sample 14-day canteen transaction dataset (August 1–14, 2025) containing 199 raw rows with realistic data quality issues.

## Dataset Overview

Each row in `Canteen_Mystery_Dataset.csv` records a transaction with the following columns:

- `Txn_Dt` — Transaction date (mixed `DD-MM-YYYY`, `DD/MM/YYYY`, and `YYYY/MM/DD` formats)
- `Time` — Transaction time (mixed 24-hour, dot-separated, and 12-hour AM/PM formats)
- `Item` — Food or beverage item ordered (inconsistent casing and whitespace)
- `Qty` — Quantity ordered (includes intentional data-entry outliers)
- `Price(Rs)` — Unit price in INR (some values prefixed with `Rs`)
- `PayMode` — Payment method (`Cash`, `UPI`, `GPay`, `Card`, `Debit Card`)
- `Temp_C` — Ambient temperature in °C (includes missing markers like `-`, `?`, `N/A`)
- `foot_fall` — Daily campus footfall (includes normal days and high-traffic event days > 1,000)
- `Remarks` — Transaction notes

## What the Script Does

1. **Data Loading:** Automatically locates `*Canteen_Mystery*` CSV or Excel files and skips any leading title rows to detect the `Txn_Dt` / `Time` header.
2. **Data Cleaning:**
   - Standardizes column names, item names, and payment modes.
   - Parses mixed date and time formats into clean `Date`, `Time_Clean`, `Hour`, and `Time_Slot` (`Morning`, `Afternoon`, `Evening`) columns.
   - Imputes missing `Temp_C` and `foot_fall` values using daily medians.
   - Removes duplicate transactions and flags data-entry errors (`Qty >= 100` or `Qty >= 30` on low-footfall days).
3. **Visualizations:** Generates side-by-side **Histograms**, **Box Plots**, and **KDE Plots** comparing transaction timing, order quantities, normal vs. event days, and temperature patterns.

## Usage

Install the required packages and run the script in the same directory as the dataset:

```bash
pip install pandas numpy matplotlib seaborn
python canteen_analysis.py
```
