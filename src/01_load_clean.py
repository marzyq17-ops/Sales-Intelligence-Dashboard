"""Section 2.1: retrieve and clean the Online Retail II dataset."""
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"
RAW_FILE = RAW_DIR / "online_retail_II.xlsx"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

# Codes that are not merchandise (postage, fees, manual entries, tests, vouchers)
NON_PRODUCT = {
    "M", "DOT", "POST", "C2", "C3", "D", "S", "B", "ADJUST", "ADJUST2",
    "AMAZONFEE", "BANK CHARGES", "CRUK", "TEST001", "TEST002", "GIFT",
}


def retrieve_data():
    """Download the dataset from UCI only if it is not already saved."""
    if RAW_FILE.exists():
        print("Raw file found:", RAW_FILE.name)
        return
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "online_retail_II.zip"
    print("Downloading from UCI...")
    urlretrieve(URL, zip_path)
    with ZipFile(zip_path) as z:
        z.extractall(RAW_DIR)


def load_data():
    """Read both yearly sheets and combine them."""
    print("Reading Excel (this takes a few minutes)...")
    sheets = pd.read_excel(RAW_FILE, sheet_name=None,
                           dtype={"Invoice": str, "StockCode": str})
    return pd.concat(sheets.values(), ignore_index=True)


def report(step, before, after):
    print(f"{step:<28} removed {before - after:>7,}  remaining {after:>9,}")


def clean_data(df):
    print(f"Raw rows: {len(df):,}")
    df = df.rename(columns={"Customer ID": "CustomerID"})
    df["StockCode"] = df["StockCode"].str.strip().str.upper()

    n = len(df)
    df = df.drop_duplicates()
    report("Exact duplicates", n, len(df))

    n = len(df)
    df = df[df["Price"] > 0]
    report("Zero or negative price", n, len(df))

    n = len(df)
    non_product = df["StockCode"].isin(NON_PRODUCT) | df["StockCode"].str.startswith("GIFT_")
    df = df[~non_product]
    report("Non-product codes", n, len(df))

    # Cancellations are KEPT so that revenue is net
    df = df.copy()
    df["IsCancellation"] = df["Invoice"].str.startswith("C")

    n = len(df)
    df = df[df["IsCancellation"] | (df["Quantity"] > 0)]
    report("Other non-positive quantity", n, len(df))

    df["Description"] = df["Description"].str.strip()
    df["CustomerID"] = df["CustomerID"].astype("Int64")
    df["Revenue"] = df["Quantity"] * df["Price"]
    df["YearMonth"] = df["InvoiceDate"].dt.strftime("%Y-%m")
    return df


def main():
    retrieve_data()
    df = clean_data(load_data())

    gross = df.loc[~df["IsCancellation"], "Revenue"].sum()
    cancelled = df.loc[df["IsCancellation"], "Revenue"].sum()
    print(f"\nGross sales  : £{gross:,.2f}")
    print(f"Cancellations: £{cancelled:,.2f}")
    print(f"Net revenue  : £{gross + cancelled:,.2f}")
    print(f"Rows without CustomerID: {df['CustomerID'].isna().sum():,}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "clean_sales.csv", index=False)
    print("Saved: data/processed/clean_sales.csv")


if __name__ == "__main__":
    main()