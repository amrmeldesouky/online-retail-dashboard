# Online Retail — Executive BI Dashboard

An interactive Streamlit + Plotly dashboard that analyzes **real transactions of a UK-based online gift retailer** (Dec 2009 – Dec 2011): revenue trends, markets, best-selling products, customer behavior and cancellations.

> **Live dashboard:** TODO — paste your Streamlit Community Cloud URL here after deployment.
> **Repository:** TODO — paste your GitHub repository URL here.

![Dashboard overview](screenshots/dashboard-overview.png)

![Charts and customers](screenshots/dashboard-charts.png)

## Business questions

1. How do revenue and order volume evolve month by month, and how does seasonality look?
2. Which countries and products drive revenue, and how concentrated is the business?
3. When (weekday and hour) do customers buy?
4. How much revenue comes from the top customers, and how large is the share of cancelled orders?

## Dataset and provenance

**Online Retail II** — real transactions of a UK-registered, non-store online retailer that mainly sells gift-ware, many customers being wholesalers.

- Source: [Online Retail II on Kaggle](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci) — originally published by the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (CC BY 4.0).
- Columns: invoice, stock code, description, quantity, invoice date, unit price (GBP), customer ID, country.
- The data contains **no product cost**, so the dashboard reports revenue, orders, customers and cancellations, not profit.

The raw download is large, so it is cleaned once with `prepare_data.py` into `data/online_retail_clean.csv.gz` (committed to the repo). The app loads that file through a relative path and `@st.cache_data`.

**Cleaning rules:** non-product stock codes (postage, bank charges, fees, manual adjustments) removed; zero prices removed; exact duplicate rows removed; invalid dates/numbers dropped; cancellation invoices (number starts with `C`) kept separately and never counted as sales; guest checkouts (no customer ID) labelled "Guest".

## Dashboard features

- **4 sidebar filters + 1 chart toggle:** country, year, customer type (registered/guest), product-name search; option to exclude the UK from the country chart. Friendly message when nothing matches.
- **5 KPI cards with deltas:** net revenue, orders, registered customers, average order value, cancelled-value rate. Deltas compare the last two *complete* months of the current selection (partial months are excluded).
- **Plotly charts:** monthly revenue + orders (dual axis), top countries, top products, weekday × hour heatmap.
- **Top-customers table** with revenue progress bars.
- **Automated insight callout** plus a concentration-risk alert.
- **Filtered CSV download** and a data-notes expander.
- Custom dark theme in `.streamlit/config.toml`.

## Metric definitions

- **Net revenue:** quantity × unit price (GBP) for sales lines.
- **Orders:** distinct invoice numbers.
- **Registered customers:** distinct customer IDs (guest checkouts have none).
- **Average order value:** revenue ÷ orders.
- **Cancelled value:** value of cancellation invoices ÷ revenue, under the same filters.

## Project structure

```text
online_retail_dashboard/
├── app.py                          # Streamlit dashboard
├── data_loader.py                  # cached loader (relative path)
├── data_prep.py                    # pandas-only cleaning and transformation
├── prepare_data.py                 # raw Kaggle CSV -> cleaned data file
├── check_data.py                   # prints a data summary for verification
├── requirements.txt
├── .gitignore
├── README.md
├── .streamlit/config.toml
├── data/
│   ├── raw/                        # put the Kaggle CSV here (git-ignored)
│   └── online_retail_clean.csv.gz  # generated, committed
└── screenshots/
```

## Run locally

1. Download the CSV from Kaggle (link above) and place it in `data/raw/`.

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python prepare_data.py
python check_data.py
streamlit run app.py
```

Open the URL printed by Streamlit, usually `http://localhost:8501`.

## Deployment: Streamlit Community Cloud

1. Make sure `data/online_retail_clean.csv.gz` exists (run `prepare_data.py`) and is committed.
2. Push the repository to GitHub (branch `main`).
3. In [Streamlit Community Cloud](https://share.streamlit.io) choose **Create app**, select the repository, branch `main`, main file `app.py`, then **Deploy**.
4. Paste the public URL at the top of this README, commit and push.

## Three actionable business recommendations

> TODO: after running the app, replace the bracketed parts with the real numbers you see.

1. **Reduce dependence on one market.** [Country] generates [x]% of revenue. Target [second/third market] with localized promotions and shipping offers, and track their share with the country filter.
2. **Plan stock and staffing around peak demand.** Revenue peaks in [months] and on [weekday] around [hour]:00. Build inventory ahead of the peak months and schedule customer service and dispatch for the peak days.
3. **Protect the best customers and cut cancellations.** The top 10% of registered customers bring [x]% of revenue, and [y]% of revenue is cancelled. Create a loyalty/wholesale program for top customers and investigate the products and customers with most cancellations.

## Quality notes

- No machine-specific file paths; the app uses paths relative to the project folder.
- `.venv/`, secrets and the raw download are excluded by `.gitignore`.
- All KPIs, charts, the table and the export respond to the sidebar filters.
- Historical data (2009–2011); not a forecast of current consumer behavior.

## Suggested Conventional Commits

```text
chore: initialize Streamlit dashboard project
feat: add data cleaning and cached loader for Online Retail II
feat: build KPI cards, filters and interactive Plotly charts
feat: add insight callouts and CSV export
docs: add README, deployment steps and business recommendations
```

## License and attribution

Educational analysis. Dataset: Online Retail II, UCI Machine Learning Repository, licensed CC BY 4.0 — keep the attribution when redistributing.
