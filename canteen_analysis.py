import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import glob

sns.set_theme(style="whitegrid")

# Works in Colab/Jupyter (display) and in a plain Python script (print)
try:
    display
except NameError:
    display = print

# ==========================================
# 1. LOAD DATA (CSV or Multi-sheet Excel)
# ==========================================
matches = glob.glob('*Canteen_Mystery*')
if matches:
    filename = matches[0]
else:
    from google.colab import files
    uploaded = files.upload()
    filename = list(uploaded.keys())[0]

print("Loaded file:", filename)

df = None
if filename.endswith('.xlsx') or filename.endswith('.xls'):
    xl = pd.ExcelFile(filename)
    print("Sheets in Excel:", xl.sheet_names)
    for sheet in xl.sheet_names:
        raw = pd.read_excel(filename, sheet_name=sheet, header=None)
        # Find row containing BOTH 'Txn_Dt' and 'Time'
        mask = raw.apply(
            lambda r: r.astype(str).str.strip().eq('Txn_Dt').any()
                  and r.astype(str).str.strip().eq('Time').any(),
            axis=1
        )
        if mask.any():
            header_row = int(raw[mask].index[0])
            df = pd.read_excel(filename, sheet_name=sheet, skiprows=header_row)
            print(f"Found data on sheet '{sheet}', skipped {header_row} rows.")
            break
else:
    header_row = 0
    with open(filename, 'r', encoding='utf-8-sig', errors='ignore') as f:
        for i, line in enumerate(f):
            clean_line = line.replace('"', '').strip()
            if clean_line.startswith('Txn_Dt,') and 'Time' in clean_line:
                header_row = i
                break
    df = pd.read_csv(filename, skiprows=header_row, encoding='utf-8-sig')
    print(f"Skipped {header_row} rows.")

print("Raw shape:", df.shape)
print("Columns:", df.columns.tolist())

# ==========================================
# 2. CLEAN DATA
# ==========================================
df.columns = df.columns.str.strip().str.replace(' ', '_')
df.rename(columns={'Price(Rs)': 'Price_Rs', 'foot_fall': 'Footfall'}, inplace=True)

# Clean Item & PayMode
df['Item'] = df['Item'].astype(str).str.strip().str.title()
df['PayMode'] = df['PayMode'].astype(str).str.strip().str.lower()
pay_map = {
    'cash': 'Cash',
    'upi': 'UPI',
    'gpay': 'GPay',
    'card': 'Card',
    'debit card': 'Debit Card'
}
df['PayMode'] = df['PayMode'].map(pay_map).fillna(df['PayMode'].str.title())

# Clean Price & Qty
df['Price_Rs'] = pd.to_numeric(
    df['Price_Rs'].astype(str).str.replace('Rs', '', regex=False).str.strip(),
    errors='coerce'
)
df['Qty'] = pd.to_numeric(df['Qty'], errors='coerce')

# Parse Mixed Dates & Times
# FIX: dayfirst=True mis-reads year-first dates (2025/08/03 became 8 Mar, not 3 Aug).
# Year-first strings are parsed with dayfirst=False, the rest (01-08-2025) with dayfirst=True.
date_str = df['Txn_Dt'].astype(str).str.strip()
year_first = date_str.str.match(r'^\d{4}[/-]')
df['Date'] = pd.NaT
df.loc[year_first, 'Date'] = pd.to_datetime(date_str[year_first], format='mixed', dayfirst=False)
df.loc[~year_first, 'Date'] = pd.to_datetime(date_str[~year_first], format='mixed', dayfirst=True)
df['Date'] = pd.to_datetime(df['Date'])
print("Date range:", df['Date'].min().date(), "to", df['Date'].max().date(),
      f"({df['Date'].nunique()} days)")

def parse_time(t):
    t = str(t).strip()
    if '.' in t and 'AM' not in t.upper() and 'PM' not in t.upper():
        t = t.replace('.', ':')
    return pd.to_datetime(t, format='mixed').time()

df['Time_Clean'] = df['Time'].apply(parse_time)
df['Hour'] = df['Time_Clean'].apply(lambda t: t.hour + t.minute / 60.0)
df['Hour_Int'] = df['Time_Clean'].apply(lambda t: t.hour)

def get_slot(h):
    if h < 11:
        return 'Morning (Breakfast)'
    elif h < 15:
        return 'Afternoon (Lunch)'
    else:
        return 'Evening (Snacks)'

df['Time_Slot'] = df['Hour_Int'].apply(get_slot)

# Clean Missing Values in Temp_C & Footfall
bad_vals = ['?', '-', 'null', 'N/A', 'NA', 'nan', '']
for col in ['Temp_C', 'Footfall']:
    df[col] = df[col].astype(str).str.strip().replace(bad_vals, np.nan)  # FIX: strip first
    df[col] = pd.to_numeric(df[col], errors='coerce')
    df[col] = df.groupby('Date')[col].transform(lambda x: x.fillna(x.median()))

# Remove Duplicates (Exact + Re-entered)
before_dedup = len(df)
df = df.drop_duplicates(subset=['Date', 'Time_Clean', 'Item', 'Qty', 'Price_Rs', 'PayMode'])
print(f"Removed {before_dedup - len(df)} duplicate rows.")

# Separate Errors vs. Busy Days
df['Is_Error'] = (df['Qty'] >= 100) | ((df['Qty'] >= 30) & (df['Footfall'] < 1000))
df['Day_Type'] = np.where(df['Footfall'] > 1000, 'Event/Busy Day', 'Normal Day')

df_clean = df[~df['Is_Error']].copy()
df_clean['Revenue'] = df_clean['Qty'] * df_clean['Price_Rs']

print("\nFlagged Data-Entry Errors:")
display(df[df['Is_Error']][['Date', 'Time_Clean', 'Item', 'Qty', 'Footfall', 'Remarks']])
print("Clean dataset shape:", df_clean.shape)
print("Event/Busy days:", sorted(df.loc[df['Day_Type'] == 'Event/Busy Day', 'Date'].dt.strftime('%d %b').unique()))

# ==========================================
# 3. VISUALIZATIONS (HISTOGRAM, BOX PLOT, KDE)
# ==========================================

# --- 1. HISTOGRAMS ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.histplot(data=df_clean, x='Hour', bins=20, color='steelblue', ax=axes[0])
axes[0].set_title('Histogram: Transaction Count by Hour of Day')
axes[0].set_xlabel('Hour of Day (24h)')
axes[0].set_ylabel('Number of Transactions')

sns.histplot(data=df_clean, x='Qty', bins=25, hue='Day_Type', multiple='stack', ax=axes[1])
axes[1].set_title('Histogram: Quantity per Order (Normal vs. Event Days)')
axes[1].set_xlabel('Quantity Sold')
axes[1].set_ylabel('Frequency')
plt.tight_layout()
plt.show()

# --- 2. BOX PLOTS ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.boxplot(data=df, x='Day_Type', y='Qty', ax=axes[0])
axes[0].set_title('Raw Data Boxplot (Extreme Outliers = Entry Errors)')
axes[0].set_ylabel('Quantity')

sns.boxplot(data=df_clean, x='Time_Slot', y='Qty', hue='Day_Type', ax=axes[1])
axes[1].set_title('Clean Qty by Time Slot (Normal vs. Event Days)')
axes[1].set_ylabel('Quantity')
axes[1].tick_params(axis='x', rotation=15)
plt.tight_layout()
plt.show()

# --- 3. KDE PLOTS ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.kdeplot(data=df_clean, x='Hour', hue='Item', common_norm=False, linewidth=2, ax=axes[0])
axes[0].set_title('KDE: When Each Item Is Ordered')
axes[0].set_xlabel('Hour of Day (24h)')
axes[0].set_ylabel('Density')

sns.kdeplot(data=df_clean, x='Temp_C', hue='Item', common_norm=False, linewidth=2, ax=axes[1])
axes[1].set_title('KDE: Does Temperature Drive What People Order?')
axes[1].set_xlabel('Temperature (°C)')
axes[1].set_ylabel('Density')
plt.tight_layout()
plt.show()
