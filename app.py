import inspect

import pandas as pd
import plotly.express as px
import streamlit as st
from plotly.subplots import make_subplots
import plotly.graph_objects as go

from data_loader import load_data

st.set_page_config(
    page_title="Online Retail | Executive BI",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Newer Streamlit uses width="stretch"; older versions use use_container_width=True.
_NEW_WIDTH_API = "width" in inspect.signature(st.plotly_chart).parameters
STRETCH = {"width": "stretch"} if _NEW_WIDTH_API else {"use_container_width": True}

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CURRENCY = "£"


def show_chart(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=60, b=10),
    )
    st.plotly_chart(fig, theme=None, **STRETCH)


def apply_filters(frame, countries, years, customer_types, matches):
    mask = (
        frame["country"].isin(countries)
        & frame["year"].isin(years)
        & frame["customer_type"].isin(customer_types)
    )
    if matches is not None:
        mask &= frame["description"].isin(matches)
    return frame[mask]


def kpis(sales_frame, cancel_frame):
    revenue = sales_frame["revenue"].sum()
    orders = sales_frame["invoice"].nunique()
    return {
        "revenue": revenue,
        "orders": orders,
        "customers": sales_frame["customer_id"].nunique(),
        "aov": revenue / orders if orders else 0.0,
        "cancel_rate": cancel_frame["revenue"].sum() / revenue * 100 if revenue else 0.0,
    }


# ---------------------------------------------------------------- load data
st.title("Online Retail Analytics")
st.caption("Executive Business Intelligence Dashboard · UK-based online gift retailer · real transactions")

try:
    data = load_data()
except Exception as exc:
    st.error("The dashboard could not load its data.")
    st.exception(exc)
    st.info("Put the Kaggle CSV in data/raw/, run `python prepare_data.py`, and commit data/online_retail_clean.csv.gz.")
    st.stop()

sales_all, cancels_all = data["sales"], data["cancels"]
if sales_all.empty:
    st.warning("The dataset contains no sales records.")
    st.stop()

# ---------------------------------------------------------------- sidebar filters (OLAP slice & dice)
st.sidebar.header("Dashboard Filters")
countries = sorted(sales_all["country"].unique())
selected_countries = st.sidebar.multiselect("Country", countries, default=countries)
years = sorted(sales_all["year"].unique().tolist())
selected_years = st.sidebar.multiselect("Year", years, default=years)
customer_types = ["Registered", "Guest"]
selected_types = st.sidebar.multiselect("Customer type", customer_types, default=customer_types)
search = st.sidebar.text_input("Product name contains", "", placeholder="e.g. heart, lantern, mug").strip()
exclude_uk = st.sidebar.checkbox("Exclude United Kingdom from country chart", value=False)

matches = None
if search:
    names = sales_all["description"].cat.categories
    matches = list(names[names.str.contains(search, case=False, regex=False)])

filter_args = (selected_countries, selected_years, selected_types, matches)
filtered = apply_filters(sales_all, *filter_args)
filtered_cancels = apply_filters(cancels_all, *filter_args)

if filtered.empty:
    st.warning("No records match the selected filters. Select at least one value in every filter or change the product search.")
    st.stop()

st.sidebar.caption(f"Showing {len(filtered):,} of {len(sales_all):,} sales lines")

# ---------------------------------------------------------------- KPI cards with deltas (last two complete months)
current = kpis(filtered, filtered_cancels)
complete = set(data["complete_months"])
months_available = [pd.Timestamp(m) for m in sorted(filtered["month_start"].unique()) if pd.Timestamp(m) in complete]

delta_values, delta_note = None, "No month-over-month comparison is available for this selection."
if len(months_available) >= 2:
    last_m, prev_m = months_available[-1], months_available[-2]
    last_k = kpis(filtered[filtered["month_start"] == last_m], filtered_cancels[filtered_cancels["month_start"] == last_m])
    prev_k = kpis(filtered[filtered["month_start"] == prev_m], filtered_cancels[filtered_cancels["month_start"] == prev_m])
    delta_values = (last_k, prev_k)
    delta_note = (f"Deltas compare the last two complete months in the selection ({last_m:%b %Y} vs {prev_m:%b %Y}). "
                  "Incomplete months are excluded from deltas.")


def delta_text(key):
    if delta_values is None:
        return None
    last_k, prev_k = delta_values
    if key == "cancel_rate":
        return f"{last_k[key] - prev_k[key]:+.1f} pts MoM"
    if not prev_k[key]:
        return None
    return f"{(last_k[key] / prev_k[key] - 1) * 100:+.1f}% MoM"


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Net Revenue", f"{CURRENCY}{current['revenue']:,.0f}", delta_text("revenue"))
c2.metric("Orders", f"{current['orders']:,}", delta_text("orders"))
c3.metric("Registered Customers", f"{current['customers']:,}", delta_text("customers"))
c4.metric("Avg Order Value", f"{CURRENCY}{current['aov']:,.2f}", delta_text("aov"))
c5.metric("Cancelled Value", f"{current['cancel_rate']:.1f}%", delta_text("cancel_rate"), delta_color="inverse")
st.caption(delta_note)

# ---------------------------------------------------------------- aggregates
country_rev = filtered.groupby("country", observed=True)["revenue"].sum().sort_values(ascending=False)
product_rev = filtered.groupby("description", observed=True).agg(
    revenue=("revenue", "sum"), units=("quantity", "sum")
).sort_values("revenue", ascending=False)
heat = filtered.pivot_table(index="weekday", columns="hour", values="revenue", aggfunc="sum", fill_value=0)
heat = heat.loc[[d for d in WEEKDAYS if d in heat.index]]
peak_day = heat.sum(axis=1).idxmax()
peak_hour = int(heat.sum(axis=0).idxmax())

registered = filtered[filtered["customer_type"] == "Registered"]
customer_rev = registered.groupby("customer_id", observed=True).agg(
    revenue=("revenue", "sum"), orders=("invoice", "nunique")
).sort_values("revenue", ascending=False)

# ---------------------------------------------------------------- automated insights
top_country_share = country_rev.iloc[0] / current["revenue"] * 100
parts = [
    f"**{country_rev.index[0]}** generates **{top_country_share:.1f}%** of revenue.",
    f"The best-selling product by revenue is **{product_rev.index[0]}** ({CURRENCY}{product_rev['revenue'].iloc[0]:,.0f}).",
    f"Sales peak on **{peak_day}s** around **{peak_hour:02d}:00**.",
]
if len(customer_rev) >= 10:
    top_decile = customer_rev["revenue"].head(max(1, len(customer_rev) // 10)).sum() / customer_rev["revenue"].sum() * 100
    parts.append(f"The top 10% of registered customers account for **{top_decile:.0f}%** of registered-customer revenue.")
st.info("**Executive insight:** " + " ".join(parts))

if top_country_share >= 80:
    st.warning(f"⚠️ **Concentration risk:** {country_rev.index[0]} is {top_country_share:.0f}% of revenue. "
               "Growth in other markets is the main diversification lever.")
else:
    st.success(f"✅ Revenue is reasonably diversified: the largest market is {top_country_share:.0f}% of the total.")

st.divider()

# ---------------------------------------------------------------- trend + countries
st.subheader("Sales Performance")
left, right = st.columns([1.6, 1])

with left:
    trend = filtered.groupby("month_start", as_index=False).agg(
        revenue=("revenue", "sum"), orders=("invoice", "nunique")
    ).sort_values("month_start")
    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_trace(go.Bar(x=trend["month_start"], y=trend["revenue"], name=f"Revenue ({CURRENCY})",
                               marker_color="#3B82F6"), secondary_y=False)
    fig_trend.add_trace(go.Scatter(x=trend["month_start"], y=trend["orders"], name="Orders", mode="lines+markers",
                                   line=dict(color="#F59E0B", width=3)), secondary_y=True)
    fig_trend.update_layout(title="Monthly Revenue and Orders", hovermode="x unified",
                            legend=dict(orientation="h", y=1.12, x=0))
    fig_trend.update_yaxes(title_text=f"Revenue ({CURRENCY})", secondary_y=False)
    fig_trend.update_yaxes(title_text="Orders", secondary_y=True)
    show_chart(fig_trend)
    partial = [m for m in trend["month_start"] if pd.Timestamp(m) not in complete]
    if partial:
        st.caption("Partial months (data does not cover the whole month): "
                   + ", ".join(f"{pd.Timestamp(m):%b %Y}" for m in partial))

with right:
    chart_countries = country_rev.drop("United Kingdom", errors="ignore") if exclude_uk else country_rev
    top_countries = chart_countries.head(10).sort_values().reset_index()
    if top_countries.empty:
        st.info("No other countries in the current selection.")
    else:
        fig_country = px.bar(top_countries, x="revenue", y="country", orientation="h", text_auto=".3s",
                             title="Top 10 Countries by Revenue" + (" (excl. UK)" if exclude_uk else ""),
                             labels={"revenue": f"Revenue ({CURRENCY})", "country": "Country"})
        show_chart(fig_country)

# ---------------------------------------------------------------- products + timing
left, right = st.columns(2)
with left:
    top_products = product_rev.head(10).sort_values("revenue").reset_index()
    fig_products = px.bar(top_products, x="revenue", y="description", orientation="h", color="units",
                          color_continuous_scale="Tealgrn", text_auto=".3s",
                          title="Top 10 Products by Revenue (color = units sold)",
                          labels={"revenue": f"Revenue ({CURRENCY})", "description": "Product", "units": "Units"})
    show_chart(fig_products)

with right:
    fig_heat = px.imshow(heat, aspect="auto", color_continuous_scale="Blues",
                         title="When Do Customers Buy? Revenue by Weekday and Hour",
                         labels={"x": "Hour of day", "y": "Weekday", "color": f"Revenue ({CURRENCY})"})
    show_chart(fig_heat)

# ---------------------------------------------------------------- customers
st.subheader("Top Customers")
if customer_rev.empty:
    st.info("No registered customers in the current selection (guest checkouts have no customer ID).")
else:
    top_customers = customer_rev.head(10).reset_index()
    top_customers["customer_id"] = top_customers["customer_id"].astype(str)
    st.dataframe(
        top_customers, hide_index=True,
        column_config={
            "customer_id": "Customer ID",
            "revenue": st.column_config.ProgressColumn(
                f"Revenue ({CURRENCY})", format=f"{CURRENCY}%.0f", min_value=0,
                max_value=float(top_customers["revenue"].max())),
            "orders": st.column_config.NumberColumn("Orders"),
        },
        **STRETCH,
    )

# ---------------------------------------------------------------- export
st.subheader("Export")
export_columns = ["invoice_date", "invoice", "stock_code", "description", "quantity", "price",
                  "revenue", "customer_id", "country"]
st.download_button(
    "Download filtered sales data (CSV)",
    data=filtered[export_columns].to_csv(index=False).encode("utf-8"),
    file_name="online_retail_filtered_sales.csv",
    mime="text/csv",
)

with st.expander("Data notes and metric definitions"):
    st.markdown(
        "- **Source:** Online Retail II (UCI Machine Learning Repository, published on Kaggle) — real transactions of a "
        f"UK online gift retailer, {data['date_min']:%b %Y} to {data['date_max']:%b %Y}.\n"
        "- **Net Revenue:** quantity × unit price (GBP) for sales lines. The data has **no cost**, so profit is not shown.\n"
        "- **Orders:** distinct invoices. **Registered Customers:** distinct customer IDs (guest checkouts have none).\n"
        "- **Avg Order Value:** revenue ÷ orders.\n"
        "- **Cancelled Value:** value of cancellation invoices (invoice numbers starting with C) ÷ revenue, same filters.\n"
        "- **Cleaning:** non-product codes (postage, fees, manual adjustments), zero prices and exact duplicate rows removed.\n"
        f"- {len(filtered):,} sales lines and {len(filtered_cancels):,} cancellation lines are in the current selection."
    )
