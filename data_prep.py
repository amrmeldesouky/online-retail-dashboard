"""Pure-pandas cleaning and preparation (no Streamlit) so it can be tested from the terminal."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_FILE = DATA_DIR / "online_retail_clean.csv.gz"

# Both Kaggle versions of the dataset (Online Retail and Online Retail II) are accepted.
ALIASES = {
    "invoice": "invoice", "invoiceno": "invoice",
    "stockcode": "stock_code",
    "description": "description",
    "quantity": "quantity",
    "invoicedate": "invoice_date",
    "price": "price", "unitprice": "price",
    "customer id": "customer_id", "customerid": "customer_id",
    "country": "country",
}
REQUIRED = ["invoice", "stock_code", "quantity", "invoice_date", "price", "country"]
CLEAN_COLUMNS = ["invoice", "stock_code", "description", "quantity", "price",
                 "invoice_date", "customer_id", "country"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PARTIAL_MONTH_TOLERANCE_DAYS = 10


def normalise_columns(frame):
    frame = frame.copy()
    frame.columns = [ALIASES.get(str(c).strip().lower(), str(c).strip().lower()) for c in frame.columns]
    return frame


def clean_raw(raw):
    """Clean the raw Kaggle table. Returns (clean_frame, stats)."""
    frame = normalise_columns(raw)
    missing = [c for c in REQUIRED if c not in frame.columns]
    if missing:
        raise ValueError(f"The CSV is missing expected columns {missing}. Found: {list(frame.columns)}")
    if "description" not in frame:
        frame["description"] = ""
    if "customer_id" not in frame:
        frame["customer_id"] = np.nan

    stats = {"raw_rows": int(len(frame))}
    frame["invoice"] = frame["invoice"].astype(str).str.strip()
    frame["stock_code"] = frame["stock_code"].astype(str).str.strip().str.upper()
    frame["description"] = frame["description"].fillna("").astype(str).str.strip().str.title()
    frame["country"] = frame["country"].fillna("Unspecified").astype(str).str.strip()
    frame["invoice_date"] = pd.to_datetime(frame["invoice_date"], errors="coerce")
    for col in ("quantity", "price", "customer_id"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")

    frame = frame.dropna(subset=["invoice_date", "quantity", "price"])
    stats["after_bad_values"] = int(len(frame))

    # Keep real products only: stock codes start with 5 digits (drops POST, D, M, BANK CHARGES, AMAZONFEE...).
    frame = frame[frame["stock_code"].str.match(r"^\d{5}")]
    stats["after_non_products"] = int(len(frame))

    frame = frame[(frame["price"] > 0) & (frame["quantity"] != 0)]
    stats["after_zero_price_qty"] = int(len(frame))

    frame = frame.drop_duplicates()
    stats["clean_rows"] = int(len(frame))

    frame["customer_id"] = frame["customer_id"].astype("Int64")
    return frame[CLEAN_COLUMNS].reset_index(drop=True), stats


def _complete_months(frame):
    """Months whose first and last observed dates are close to the real month boundaries."""
    span = frame.groupby("month_start")["invoice_date"].agg(["min", "max"])
    tolerance = pd.Timedelta(days=PARTIAL_MONTH_TOLERANCE_DAYS)
    month_end = span.index + pd.offsets.MonthEnd(0)
    ok = (span["min"] <= span.index + tolerance) & (span["max"] >= month_end - tolerance)
    return [pd.Timestamp(m) for m in span.index[ok]]


def build_dataset(clean):
    """Turn the clean table into the dashboard tables (sales and cancellations)."""
    frame = clean.copy()
    frame["invoice"] = frame["invoice"].astype(str)
    frame["stock_code"] = frame["stock_code"].astype(str)
    frame["description"] = frame["description"].fillna("").astype(str)
    frame["country"] = frame["country"].fillna("Unspecified").astype(str)
    frame["invoice_date"] = pd.to_datetime(frame["invoice_date"])
    frame["customer_id"] = pd.to_numeric(frame["customer_id"], errors="coerce").astype("Int64")

    frame["is_cancel"] = frame["invoice"].str.upper().str.startswith("C")
    frame["revenue"] = frame["quantity"].abs() * frame["price"]
    frame["year"] = frame["invoice_date"].dt.year.astype("int64")
    frame["month_start"] = frame["invoice_date"].dt.to_period("M").dt.to_timestamp()
    frame["weekday"] = frame["invoice_date"].dt.day_name()
    frame["hour"] = frame["invoice_date"].dt.hour.astype("int64")
    frame["customer_type"] = np.where(frame["customer_id"].isna(), "Guest", "Registered")

    # Category dtype keeps ~1M rows light enough for a free Streamlit deployment.
    for col in ("invoice", "stock_code", "description", "country", "customer_type"):
        frame[col] = frame[col].astype("category")

    sales = frame[~frame["is_cancel"] & (frame["quantity"] > 0)].reset_index(drop=True)
    cancels = frame[frame["is_cancel"]].reset_index(drop=True)
    return {
        "sales": sales,
        "cancels": cancels,
        "complete_months": _complete_months(frame),
        "date_min": frame["invoice_date"].min(),
        "date_max": frame["invoice_date"].max(),
    }
