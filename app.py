from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="Karachi Service Insights", page_icon="◆", layout="wide")

INK = "#183047"
MUTED = "#718096"
TEAL = "#087E8B"
GOLD = "#E9A23B"
CORAL = "#DF705B"
PALETTE = [TEAL, GOLD, "#8064A2", CORAL, "#4E84A8", "#6C9A78", "#49A5A0"]
DATA_DIR = Path(__file__).parent / "messy"


def normalize_area(series: pd.Series) -> pd.Series:
    area = series.astype("string").str.strip().str.lower()
    area = area.replace({
        "gulistan e johar": "gulistan-e-johar",
        "gulshan e iqbal": "gulshan-e-iqbal",
    })
    area = area.str.title().replace({"Dha": "DHA", "Pechs": "PECHS", "Fb Area": "FB Area"})
    return area


def clean_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Load project CSVs and make notebook-aligned, non-destructive cleaned copies."""
    raw_bookings = pd.read_csv(DATA_DIR / "bookings_messy.csv")
    raw_customers = pd.read_csv(DATA_DIR / "customers_messy.csv")
    raw_payments = pd.read_csv(DATA_DIR / "payments_messy.csv")

    b = raw_bookings.drop_duplicates().copy()
    c = raw_customers.drop_duplicates().copy()
    p = raw_payments.drop_duplicates().copy()

    b["area"] = normalize_area(b["area"])
    for col in ("status", "channel"):
        b[col] = b[col].astype("string").str.strip().str.lower().str.title()
    b["status"] = b["status"].replace({"No-Show": "No-show", "In Progress": "In Progress"})
    b["booked_at"] = pd.to_datetime(b["booked_at"], errors="coerce", format="mixed")
    b["scheduled_for"] = pd.to_datetime(b["scheduled_for"], errors="coerce", format="mixed")
    b["quoted_price_pkr"] = pd.to_numeric(b["quoted_price_pkr"], errors="coerce")
    invalid_price = b["quoted_price_pkr"].le(0)
    b.loc[invalid_price, "quoted_price_pkr"] = pd.NA
    price_median = b["quoted_price_pkr"].median()
    b["quoted_price_pkr"] = b["quoted_price_pkr"].fillna(price_median)

    c["area"] = normalize_area(c["area"])
    c["city"] = c["city"].astype("string").str.strip().replace({"KHI": "Karachi", "khi": "Karachi"})
    c["signup_date"] = pd.to_datetime(c["signup_date"], errors="coerce", format="mixed")
    # Mirrors the notebook and keeps personal contact details out of the dashboard.
    c = c.drop(columns=["email", "phone"], errors="ignore")

    p["method"] = p["method"].astype("string").str.strip().str.lower().replace({"jazz cash": "jazzcash"}).str.title()
    p["method"] = p["method"].replace({"Jazzcash": "JazzCash"})
    p["paid_at"] = pd.to_datetime(p["paid_at"], errors="coerce", format="mixed")
    p["amount_pkr"] = pd.to_numeric(p["amount_pkr"], errors="coerce")
    p["is_flagged_fraud"] = pd.to_numeric(p["is_flagged_fraud"], errors="coerce").fillna(0).astype(int).astype(bool)

    stats = {
        "bookings": {
            "source_rows": len(raw_bookings), "duplicates": int(raw_bookings.duplicated().sum()),
            "clean_rows": len(b), "missing_price": int(raw_bookings["quoted_price_pkr"].isna().sum()),
            "invalid_price": int(invalid_price.sum()),
            "price_outliers": int(b["quoted_price_pkr"].gt(b["quoted_price_pkr"].quantile(.99)).sum()),
            "invalid_dates": int(b[["booked_at", "scheduled_for"]].isna().any(axis=1).sum()),
            "area_before": int(raw_bookings["area"].nunique()), "area_after": int(b["area"].nunique()),
        },
        "customers": {
            "source_rows": len(raw_customers), "duplicates": int(raw_customers.duplicated().sum()),
            "clean_rows": len(c), "missing_email": int(raw_customers["email"].isna().sum()),
            "area_before": int(raw_customers["area"].nunique()), "area_after": int(c["area"].nunique()),
            "city_before": int(raw_customers["city"].nunique()), "city_after": int(c["city"].nunique()),
            "invalid_dates": int(c["signup_date"].isna().sum()),
            "repeat_ids": int(c["customer_id"].duplicated().sum()),
        },
        "payments": {
            "source_rows": len(raw_payments), "duplicates": int(raw_payments.duplicated().sum()),
            "clean_rows": len(p), "invalid_dates": int(p["paid_at"].isna().sum()),
            "missing_amount": int(p["amount_pkr"].isna().sum()),
            "fraud_flags": int(p["is_flagged_fraud"].sum()),
            "method_before": int(raw_payments["method"].nunique()), "method_after": int(p["method"].nunique()),
        },
    }
    return b, c, p, stats


@st.cache_data(show_spinner="Loading and cleaning the three datasets…")
def cached_clean_data():
    return clean_data()


def style_chart(fig, height: int = 320):
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=48, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", color=INK, size=12),
        title=dict(font=dict(size=16, color=INK), x=0.02, xanchor="left"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E5EAF0", tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor="#EEF1F4", zeroline=False, tickfont=dict(color=MUTED))
    return fig


st.markdown("""
<style>
.stApp {background:#F4F7F9; color:#183047;}
.block-container {max-width:1500px; padding-top:1.6rem; padding-bottom:3rem;}
.hero {background:linear-gradient(112deg,#173B4A,#087E8B); color:white; border-radius:18px; padding:26px 30px; margin:0 0 18px;}
.hero h1 {font-size:29px; line-height:1.2; margin:0 0 7px; font-weight:700;}
.hero p {margin:0; color:#D8EBED; font-size:14px;}
.kpi,.quality {background:#fff; border:1px solid #E5EBEF; border-radius:14px; padding:15px 17px; min-height:100px;}
.kpi-label,.quality-label {color:#718096; font-size:11px; font-weight:700; letter-spacing:.06em; text-transform:uppercase;}
.kpi-value {color:#183047; font-size:25px; line-height:1.3; font-weight:700; padding-top:5px;}
.kpi-note,.quality-note {color:#8995A3; font-size:11px; margin-top:3px; line-height:1.35;}
.quality-value {font-size:21px; font-weight:700; color:#183047; padding-top:5px;}
.section {font-size:18px; font-weight:700; color:#183047; margin:20px 0 10px;}
.dataset-head {font-size:15px; font-weight:700; padding:9px 12px; border-radius:9px; margin:0 0 8px; background:#E7F2F3; color:#155C66;}
div[data-testid="stPlotlyChart"] {background:#fff; border:1px solid #E5EBEF; border-radius:14px; padding:7px 7px 0;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>Karachi Service Insights</h1><p>Bookings, customer profiles, and payment activity in one view · cleaned copies · interactive filters</p></div>', unsafe_allow_html=True)

try:
    bookings, customers, payments, quality = cached_clean_data()
except Exception as exc:
    st.error(f"Could not load all three CSV files from the messy folder: {exc}")
    st.stop()

timeline = pd.concat([
    bookings["booked_at"].rename("event"), customers["signup_date"].rename("event"), payments["paid_at"].rename("event")
]).dropna()
min_day, max_day = timeline.min().date(), timeline.max().date()

with st.sidebar:
    st.markdown("## Dashboard filters")
    st.caption("Selections update all three datasets and charts together.")
    date_range = st.date_input("Activity date range", value=(min_day, max_day), min_value=min_day, max_value=max_day)
    all_areas = sorted(set(bookings["area"].dropna()) | set(customers["area"].dropna()))
    areas = st.multiselect("Area", all_areas, default=all_areas)
    statuses = sorted(bookings["status"].dropna().unique())
    channels = sorted(bookings["channel"].dropna().unique())
    languages = sorted(customers["preferred_language"].dropna().unique())
    genders = sorted(customers["gender"].dropna().unique())
    methods = sorted(payments["method"].dropna().unique())
    selected_status = st.multiselect("Booking status", statuses, default=statuses)
    selected_channel = st.multiselect("Booking channel", channels, default=channels)
    selected_language = st.multiselect("Customer language", languages, default=languages)
    selected_gender = st.multiselect("Customer gender", genders, default=genders)
    selected_method = st.multiselect("Payment method", methods, default=methods)
    fraud_only = st.toggle("Flagged payments only", value=False)

if date_range and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
else:
    start, end = pd.Timestamp(min_day), pd.Timestamp(max_day) + pd.Timedelta(days=1)

fb = bookings[
    bookings["area"].isin(areas) & bookings["status"].isin(selected_status) & bookings["channel"].isin(selected_channel)
    & bookings["booked_at"].between(start, end)
].copy()
fc = customers[
    customers["area"].isin(areas) & customers["preferred_language"].isin(selected_language)
    & customers["gender"].isin(selected_gender) & customers["signup_date"].between(start, end)
].copy()
fp = payments[
    payments["method"].isin(selected_method) & payments["paid_at"].between(start, end)
].copy()
if fraud_only:
    fp = fp[fp["is_flagged_fraud"]]

# Link payment results to bookings under the active booking selections.
fp = fp[fp["booking_id"].isin(fb["booking_id"])]

completed = int(fb["status"].eq("Completed").sum())
completed_rate = completed / len(fb) * 100 if len(fb) else 0
metrics = [
    ("Bookings", f"{len(fb):,}", f"{quality['bookings']['clean_rows']:,} cleaned total"),
    ("Customers", f"{fc['customer_id'].nunique():,}", f"{len(fc):,} matching customer rows"),
    ("Payments", f"{len(fp):,}", f"{int(fp['is_flagged_fraud'].sum()):,} flagged in current view"),
    ("Completed bookings", f"{completed_rate:.1f}%", f"{completed:,} of {len(fb):,} selected bookings"),
]
metric_cols = st.columns(4)
for col, (label, value, note) in zip(metric_cols, metrics):
    col.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

st.markdown('<div class="section">All three datasets · current filter selection</div>', unsafe_allow_html=True)
book_col, cust_col, pay_col = st.columns(3, gap="medium")

with book_col:
    st.markdown('<div class="dataset-head">Bookings</div>', unsafe_allow_html=True)
    status_data = fb["status"].value_counts().rename_axis("Status").reset_index(name="Bookings")
    fig = px.bar(status_data, x="Bookings", y="Status", orientation="h", color="Status", color_discrete_sequence=PALETTE, title="Booking status")
    fig.update_layout(showlegend=False)
    st.plotly_chart(style_chart(fig), use_container_width=True)
    channel_data = fb["channel"].value_counts().rename_axis("Channel").reset_index(name="Bookings")
    fig = px.pie(channel_data, names="Channel", values="Bookings", hole=.52, color_discrete_sequence=PALETTE, title="Booking channel")
    fig.update_traces(textposition="inside", textinfo="percent", insidetextfont=dict(color="white"))
    st.plotly_chart(style_chart(fig), use_container_width=True)
    st.metric("Median quoted price", f"PKR {fb['quoted_price_pkr'].median():,.0f}" if len(fb) else "—")

with cust_col:
    st.markdown('<div class="dataset-head">Customers</div>', unsafe_allow_html=True)
    area_data = fc["area"].value_counts().head(10).rename_axis("Area").reset_index(name="Customers").sort_values("Customers")
    fig = px.bar(area_data, x="Customers", y="Area", orientation="h", color="Customers", color_continuous_scale=["#BCE0DE", TEAL], title="Top customer areas")
    fig.update_coloraxes(showscale=False)
    st.plotly_chart(style_chart(fig, 370), use_container_width=True)
    lang_data = fc["preferred_language"].value_counts().rename_axis("Language").reset_index(name="Customers")
    fig = px.pie(lang_data, names="Language", values="Customers", hole=.52, color_discrete_sequence=PALETTE, title="Preferred language")
    fig.update_traces(textposition="inside", textinfo="percent", insidetextfont=dict(color="white"))
    st.plotly_chart(style_chart(fig), use_container_width=True)
    st.metric("Unique customer areas", f"{fc['area'].nunique():,}")

with pay_col:
    st.markdown('<div class="dataset-head">Payments</div>', unsafe_allow_html=True)
    method_data = fp["method"].value_counts().rename_axis("Method").reset_index(name="Payments").sort_values("Payments")
    fig = px.bar(method_data, x="Payments", y="Method", orientation="h", color="Method", color_discrete_sequence=PALETTE, title="Payment method")
    fig.update_layout(showlegend=False)
    st.plotly_chart(style_chart(fig), use_container_width=True)
    fraud_data = fp.assign(Fraud=fp["is_flagged_fraud"].map({True: "Flagged", False: "Not flagged"})).groupby(["method", "Fraud"]).size().rename("Payments").reset_index()
    fig = px.bar(fraud_data, x="method", y="Payments", color="Fraud", barmode="stack", color_discrete_map={"Flagged": CORAL, "Not flagged": "#81B8B4"}, title="Flagged payments by method")
    fig.update_layout(xaxis_title=None, legend_title=None)
    fig.update_xaxes(tickangle=-25)
    st.plotly_chart(style_chart(fig), use_container_width=True)
    st.metric("Paid amount", f"PKR {fp['amount_pkr'].sum():,.0f}" if len(fp) else "PKR 0")

st.markdown('<div class="section">Activity trends · bookings, signups, and payments</div>', unsafe_allow_html=True)
trend_cols = st.columns(3, gap="medium")
trend_sources = [
    (trend_cols[0], fb, "booked_at", "Bookings", "Bookings by month", TEAL),
    (trend_cols[1], fc, "signup_date", "Customers", "Customer signups by month", "#8064A2"),
    (trend_cols[2], fp, "paid_at", "Payments", "Payments by month", GOLD),
]
for col, frame, date_col, value_label, title, color in trend_sources:
    with col:
        trend = frame.dropna(subset=[date_col]).assign(Month=lambda d: d[date_col].dt.to_period("M").dt.to_timestamp()).groupby("Month").size().rename(value_label).reset_index()
        fig = px.line(trend, x="Month", y=value_label, markers=True, title=title, color_discrete_sequence=[color])
        fig.update_traces(line=dict(width=2.5))
        st.plotly_chart(style_chart(fig, 285), use_container_width=True)

st.markdown('<div class="section">Data quality · before and after cleaning</div>', unsafe_allow_html=True)
quality_cols = st.columns(3, gap="medium")
quality_definitions = [
    ("Bookings", "bookings", [
        ("Exact duplicates removed", lambda q: str(q["duplicates"])),
        ("Missing prices", lambda q: f"{q['missing_price']} · filled with median"),
        ("Non-positive prices", lambda q: str(q["invalid_price"])),
        ("99th percentile outliers", lambda q: str(q["price_outliers"])),
        ("Area variants", lambda q: f"{q['area_before']} → {q['area_after']}"),
        ("Invalid event dates", lambda q: str(q["invalid_dates"])),
    ]),
    ("Customers", "customers", [
        ("Exact duplicates removed", lambda q: str(q["duplicates"])),
        ("Emails missing", lambda q: str(q["missing_email"])),
        ("Area variants", lambda q: f"{q['area_before']} → {q['area_after']}"),
        ("City variants", lambda q: f"{q['city_before']} → {q['city_after']}"),
        ("Repeated customer IDs", lambda q: str(q["repeat_ids"])),
        ("Invalid signup dates", lambda q: str(q["invalid_dates"])),
    ]),
    ("Payments", "payments", [
        ("Exact duplicates removed", lambda q: str(q["duplicates"])),
        ("Payment method variants", lambda q: f"{q['method_before']} → {q['method_after']}"),
        ("Missing amounts", lambda q: str(q["missing_amount"])),
        ("Invalid payment dates", lambda q: str(q["invalid_dates"])),
        ("Fraud flags", lambda q: str(q["fraud_flags"])),
        ("Clean rows", lambda q: f"{q['clean_rows']:,} / {q['source_rows']:,}"),
    ]),
]
for col, (title, key, items) in zip(quality_cols, quality_definitions):
    with col:
        st.markdown(f'<div class="dataset-head">{title}</div>', unsafe_allow_html=True)
        q = quality[key]
        for label, value_fn in items:
            st.markdown(f'<div class="quality" style="min-height:70px;margin-bottom:8px"><div class="quality-label">{label}</div><div class="quality-value">{value_fn(q)}</div></div>', unsafe_allow_html=True)

with st.expander("Cleaning applied"):
    st.markdown("""
    - **Bookings:** exact duplicates removed; area whitespace/case/spelling normalized; status and channel labels standardized; booking/scheduled timestamps parsed; missing or non-positive quoted prices set to missing and filled with the median. High price outliers are counted, retained, and disclosed.
    - **Customers:** exact duplicates removed; area labels normalized with the notebook's Gulistan-e-Johar and Gulshan-e-Iqbal spelling fixes; `KHI` mapped to Karachi; signup dates parsed; email and phone hidden from the cleaned dashboard view.
    - **Payments:** exact duplicates removed; `jazz cash` merged with `JazzCash`; payment dates and amounts parsed; fraud flags converted to booleans.
    - Source CSVs are left untouched. Repeated customer IDs and outlier values remain visible as checks rather than being silently merged or discarded.
    """)

st.markdown('<div class="section">Cleaned records · all three files</div>', unsafe_allow_html=True)
table_cols = st.columns(3, gap="medium")
with table_cols[0]:
    with st.expander(f"Bookings ({len(fb):,} filtered rows)"):
        st.dataframe(fb, use_container_width=True, hide_index=True)
with table_cols[1]:
    with st.expander(f"Customers ({len(fc):,} filtered rows)"):
        st.dataframe(fc, use_container_width=True, hide_index=True)
with table_cols[2]:
    with st.expander(f"Payments ({len(fp):,} filtered rows)"):
        st.dataframe(fp, use_container_width=True, hide_index=True)

st.caption("All three source files are loaded from `messy/`. Metrics and charts use cleaned copies and respond to the shared filters.")
