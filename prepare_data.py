"""Turn the raw Kaggle CSV into a small cleaned file that the app (and GitHub) can use.

1. Download the dataset from Kaggle and put the CSV file inside  data/raw/
2. Run:  python prepare_data.py
It writes data/online_retail_clean.csv.gz  (commit this file; data/raw/ is git-ignored).
"""
import pandas as pd

import data_prep


def read_raw(path):
    for encoding in ("utf-8", "latin1"):
        try:
            return pd.read_csv(path, dtype=str, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Could not read {path.name} as utf-8 or latin1.")


def main():
    files = sorted(data_prep.RAW_DIR.glob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV found in {data_prep.RAW_DIR}. Download the dataset from Kaggle and place the CSV there.")
    print("Reading:", ", ".join(f.name for f in files))
    raw = pd.concat([read_raw(f) for f in files], ignore_index=True)

    clean, stats = data_prep.clean_raw(raw)
    print(f"Raw rows                      : {stats['raw_rows']:,}")
    print(f"After removing bad values     : {stats['after_bad_values']:,}")
    print(f"After removing non-products   : {stats['after_non_products']:,}")
    print(f"After removing zero price/qty : {stats['after_zero_price_qty']:,}")
    print(f"After removing duplicates     : {stats['clean_rows']:,}")

    data_prep.CLEAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(data_prep.CLEAN_FILE, index=False, compression="gzip")
    size_mb = data_prep.CLEAN_FILE.stat().st_size / 1024 / 1024
    print(f"Saved {data_prep.CLEAN_FILE.name} ({size_mb:.1f} MB)")
    if size_mb > 90:
        print("WARNING: GitHub rejects files over 100 MB - tell me and I will shrink the file.")


if __name__ == "__main__":
    main()
