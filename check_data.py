"""Run after prepare_data.py:  python check_data.py
Prints a summary of what the dashboard will show. Send me the output if anything looks wrong."""
import pandas as pd

import data_prep


def main():
    for path in sorted(data_prep.RAW_DIR.glob("*.csv")):
        head = pd.read_csv(path, nrows=3, dtype=str, encoding="latin1")
        print(f"Raw file {path.name}: columns = {list(head.columns)}")

    if not data_prep.CLEAN_FILE.exists():
        raise SystemExit("data/online_retail_clean.csv.gz is missing - run python prepare_data.py first.")
    clean = pd.read_csv(data_prep.CLEAN_FILE, dtype={"invoice": str, "stock_code": str})
    data = data_prep.build_dataset(clean)
    sales, cancels = data["sales"], data["cancels"]

    revenue = sales["revenue"].sum()
    top_country = sales.groupby("country", observed=True)["revenue"].sum().sort_values(ascending=False)
    guest_share = sales.loc[sales["customer_type"] == "Guest", "revenue"].sum() / revenue * 100

    print("\n=== Dashboard summary ===")
    print(f"Date range           : {data['date_min']:%Y-%m-%d} -> {data['date_max']:%Y-%m-%d}")
    print(f"Sales lines          : {len(sales):,}   | cancellation lines: {len(cancels):,}")
    print(f"Net revenue          : {revenue:,.0f}")
    print(f"Orders (invoices)    : {sales['invoice'].nunique():,}")
    print(f"Registered customers : {sales['customer_id'].nunique():,}   | guest revenue share: {guest_share:.1f}%")
    print(f"Countries            : {sales['country'].nunique()}  (top: {top_country.index[0]} = {top_country.iloc[0] / revenue * 100:.1f}%)")
    print(f"Complete months      : {len(data['complete_months'])}  (partial months are flagged in the app)")
    print(f"Cancelled value rate : {cancels['revenue'].sum() / revenue * 100:.1f}% of revenue")


if __name__ == "__main__":
    main()
