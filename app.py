# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
import os
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import load_marketing_data
from src.cleaning import clean_marketing_data
from src.metrics import add_core_marketing_metrics, summarize_overall_kpis
from src.campaign_analysis import analyze_campaign_performance
from src.customer_analysis import compute_rfm_and_ltv
from src.segmentation import segment_customers_kmeans, summarize_segments
from src.alerts import check_marketing_alerts
from src.reporting import export_marketing_report
from src.api_connectors import fetch_meta_ads_insights, fetch_paystack_transactions

load_dotenv()

st.set_page_config(
    page_title="Marketing Intelligence Overview",
    page_icon="📊",
    layout="wide",
)

# --- Custom SaaS UI Styling ---
st.markdown(
    """
    <style>
    /* Main canvas background */
    .stApp {
        background-color: #F4F5F7;
    }
    /* Dark obsidian sidebar */
    section[data-testid="stSidebar"] {
        background-color: #141619 !important;
    }
    section[data-testid="stSidebar"] * {
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] select,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #22252A !important;
        color: #FFFFFF !important;
        border-color: #333842 !important;
    }
    section[data-testid="stSidebar"] button {
        background-color: #2A2E35 !important;
        border: 1px solid #3E4450 !important;
        border-radius: 10px !important;
    }
    /* Dark file uploader dropzone in sidebar */
    section[data-testid="stSidebar"] section[data-testid="stFileUploaderDropzone"] {
        background-color: #22252A !important;
        border: 1px dashed #475569 !important;
        border-radius: 12px !important;
    }
    section[data-testid="stSidebar"] section[data-testid="stFileUploaderDropzone"] small {
        color: #94A3B8 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        background-color: #22252A !important;
        border-color: #64748B !important;
    }
    /* Keep main canvas channel filter pills sleek obsidian black */
    div[data-testid="stPills"] button[aria-pressed="true"],
    div[data-testid="stButtonGroup"] button[aria-pressed="true"] {
        background-color: #141619 !important;
        border-color: #141619 !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stPills"] button[aria-pressed="true"] *,
    div[data-testid="stButtonGroup"] button[aria-pressed="true"] * {
        color: #FFFFFF !important;
    }
    /* Rounded white SaaS cards */
    .saas-card {
        background-color: #FFFFFF;
        border-radius: 18px;
        padding: 20px 22px;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
        border: 1px solid #ECEEF2;
        margin-bottom: 16px;
    }
    /* Style native bordered containers to match .saas-card */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border-radius: 18px !important;
        padding: 10px 12px;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
        border: 1px solid #ECEEF2 !important;
    }
    .card-title {
        font-size: 13px;
        font-weight: 600;
        color: #64748B;
        margin-bottom: 8px;
    }
    .kpi-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: clamp(20px, 1.8vw, 25px);
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.5px;
        line-height: 1.15;
    }
    .pill-green, .pill-red {
        font-size: 11px;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
        white-space: nowrap;
        flex-shrink: 0;
    }
    .pill-green {
        background-color: #DCFCE7;
        color: #15803D;
    }
    .pill-red {
        background-color: #FEE2E2;
        color: #B91C1C;
    }
    .kpi-sub {
        font-size: 12px;
        color: #94A3B8;
        margin-bottom: 12px;
    }
    .progress-wrap {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .progress-bg {
        flex-grow: 1;
        height: 6px;
        background-color: #E2E8F0;
        border-radius: 999px;
        overflow: hidden;
    }
    .progress-fill-green {
        height: 100%;
        background: linear-gradient(90deg, #86EFAC, #22C55E);
        border-radius: 999px;
    }
    .progress-fill-coral {
        height: 100%;
        background: linear-gradient(90deg, #FCA5A5, #EF4444);
        border-radius: 999px;
    }
    .progress-pct {
        font-size: 12px;
        font-weight: 600;
        color: #475569;
    }
    /* Gradient Efficiency Bar (Top Hero Card) */
    .gradient-bar-bg {
        width: 100%;
        height: 36px;
        background-color: #F1F5F9;
        border-radius: 12px;
        overflow: hidden;
        margin: 12px 0 8px 0;
    }
    .gradient-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #FCA5A5 0%, #FDE047 45%, #86EFAC 100%);
        border-radius: 12px;
        display: flex;
        align-items: center;
        padding-left: 14px;
        font-size: 12px;
        font-weight: 600;
        color: #1E293B;
    }
    /* Leaderboard list items */
    .leader-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 0;
        border-bottom: 1px solid #F1F5F9;
    }
    .leader-row:last-child {
        border-bottom: none;
    }
    .leader-name {
        font-size: 13.5px;
        font-weight: 600;
        color: #0F172A;
    }
    .leader-sub {
        font-size: 11.5px;
        color: #94A3B8;
    }
    .star-badge {
        background-color: #FEF9C3;
        color: #A16207;
        font-size: 12px;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 999px;
        white-space: nowrap;
    }
    /* Style all Plotly charts as rounded white SaaS cards */
    div[data-testid="stPlotlyChart"] {
        background-color: #FFFFFF;
        border-radius: 18px;
        padding: 14px 16px;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
        border: 1px solid #ECEEF2;
        overflow: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Sidebar: Dark Navigation & Controls ---
st.sidebar.markdown("## ✳️ TOOTA ANALYTICS")
st.sidebar.caption("Marketing Intelligence Engine")
st.sidebar.divider()

data_source = st.sidebar.radio(
    "Data Source",
    options=[
        "CSV Upload / Sample",
        "Live Meta Ads API",
        "Live Paystack API",
        "Combined: Meta Ads + Paystack",
    ],
    index=0,
)
currency = st.sidebar.selectbox("Display Currency", options=["₦", "$", "£", "€"], index=0)

raw_df: pd.DataFrame | None = None

if data_source == "CSV Upload / Sample":
    uploaded_file = st.sidebar.file_uploader("Upload Raw Marketing CSV", type=["csv"])
    default_csv_path = Path("data/raw/sample_lagos_ecommerce.csv")
    if uploaded_file is not None:
        raw_df = pd.read_csv(uploaded_file)
    elif default_csv_path.is_file():
        raw_df = load_marketing_data(default_csv_path)
else:
    use_meta = data_source in ("Live Meta Ads API", "Combined: Meta Ads + Paystack")
    use_paystack = data_source in ("Live Paystack API", "Combined: Meta Ads + Paystack")

    meta_account_id = ""
    meta_token = ""
    date_preset = "last_30d"
    paystack_key = ""
    paystack_pages = 5

    if use_meta:
        st.sidebar.markdown("**Meta Ads Credentials**")
        meta_account_id = st.sidebar.text_input("Ad Account ID", value=os.getenv("META_AD_ACCOUNT_ID", ""))
        meta_token = st.sidebar.text_input("Meta Access Token", value=os.getenv("META_ACCESS_TOKEN", ""), type="password")
        date_preset = st.sidebar.selectbox("Date Range", options=["last_7d", "last_14d", "last_30d", "last_90d"], index=2)

    if use_paystack:
        st.sidebar.markdown("**Paystack Credentials**")
        paystack_key = st.sidebar.text_input("Paystack Secret Key", value=os.getenv("PAYSTACK_SECRET_KEY", ""), type="password")
        paystack_pages = st.sidebar.slider("Max Pages (100 tx/page)", min_value=1, max_value=20, value=5)

    if st.sidebar.button("🔄 Fetch Live Data"):
        frames: list[pd.DataFrame] = []
        try:
            with st.spinner("Syncing live API data..."):
                if use_meta:
                    if not meta_account_id or not meta_token:
                        st.sidebar.error("Enter Meta Ad Account ID & Token.")
                        st.stop()
                    frames.append(fetch_meta_ads_insights(meta_account_id, meta_token, date_preset))
                if use_paystack:
                    if not paystack_key:
                        st.sidebar.error("Enter Paystack Secret Key.")
                        st.stop()
                    frames.append(fetch_paystack_transactions(paystack_key, max_pages=paystack_pages))

            non_empty = [df for df in frames if not df.empty]
            if non_empty:
                st.session_state["api_live_df"] = pd.concat(non_empty, ignore_index=True)
                st.sidebar.success(f"Synced {len(st.session_state['api_live_df']):,} rows!")
            else:
                st.sidebar.warning("Zero records returned for this range.")
        except Exception as exc:
            st.sidebar.error(str(exc))

    raw_df = st.session_state.get("api_live_df")

st.sidebar.divider()
st.sidebar.subheader("🚨 Alert Thresholds")
min_roas = st.sidebar.slider("Min Target ROAS (x)", 0.5, 10.0, 1.5, 0.1)
min_ctr = st.sidebar.slider("Min Target CTR (%)", 0.1, 10.0, 1.0, 0.1)
n_clusters = st.sidebar.slider("ML Customer Segments (K)", 2, 6, 4, 1)


@st.cache_data
def run_cleaning_and_metrics(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_marketing_data(df)
    return add_core_marketing_metrics(cleaned)


if raw_df is None or raw_df.empty:
    st.info("👋 Upload a CSV or click **Fetch Live Data** in the sidebar to launch your Overview.")
    st.stop()

enriched_df = run_cleaning_and_metrics(raw_df)

# --- Top Header & Interactive Pill Filters ---
header_left, header_right = st.columns([2, 1.5])
with header_left:
    st.markdown("<h1 style='margin-bottom:0; color:#0F172A;'>Overview</h1>", unsafe_allow_html=True)
    st.caption("Real-time Ad Spend Efficiency, Revenue Trends & Customer Intelligence")

with header_right:
    if "channel" in enriched_df.columns:
        channels = ["All Channels"] + sorted(enriched_df["channel"].dropna().unique().tolist())
        selected_pill = st.pills("Filter Channel", options=channels, default="All Channels", label_visibility="collapsed")
        if selected_pill and selected_pill != "All Channels":
            enriched_df = enriched_df[enriched_df["channel"] == selected_pill]

overall_kpis = summarize_overall_kpis(enriched_df)
campaign_df = (
    analyze_campaign_performance(enriched_df, group_col="campaign", sort_by="revenue")
    if "campaign" in enriched_df.columns
    else None
)

# --- Hero Section: 2-Column Layout (Matches Reference Mockup) ---
hero_left, hero_right = st.columns([1.85, 1])

with hero_left:
    total_rev = overall_kpis.get("total_revenue", 0.0)
    total_spend = overall_kpis.get("total_spend", 0.0)
    roas_val = overall_kpis.get("overall_roas", 0.0)
    profit_margin = min(
        100,
        max(5, int(((total_rev - total_spend) / total_rev * 100) if total_rev > 0 else 0)),
    )

    st.markdown(
        f"""
        <div class="saas-card">
            <div class="card-title">Total Attributed Revenue</div>
            <div class="kpi-row">
                <span class="kpi-value">{currency}{total_rev:,.0f}</span>
                <span class="pill-green">{profit_margin}% Net Margin</span>
            </div>
            <div class="kpi-sub">Performance Trends Over Time</div>
            <div class="gradient-bar-bg">
                <div class="gradient-bar-fill" style="width: {min(100, int(roas_val / 6 * 100))}%">
                    Spend Efficiency • {roas_val:.2f}x ROAS
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Revenue trends chart
    if "date" in enriched_df.columns and "revenue" in enriched_df.columns:
        daily_df = (
            enriched_df.dropna(subset=["date"])
            .groupby("date", as_index=False)[["revenue", "spend"]]
            .sum()
            .sort_values("date")
        )
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Bar(
                x=daily_df["date"],
                y=daily_df["revenue"],
                name="Revenue",
                marker=dict(
                    color=daily_df["revenue"],
                    colorscale=[[0, "#FCA5A5"], [0.5, "#FDE047"], [1, "#86EFAC"]],
                ),
            )
        )
        fig_trend.update_layout(
            title=dict(text="Revenue Trends Over Time", font=dict(size=15, color="#0F172A")),
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=240,
            margin=dict(l=16, r=16, t=42, b=16),
            xaxis=dict(showgrid=False, title=""),
            yaxis=dict(showgrid=True, gridcolor="#F1F5F9", title=""),
            showlegend=False,
        )
        st.plotly_chart(fig_trend, width="stretch")

with hero_right:
    rows_html = ""
    if campaign_df is not None and not campaign_df.empty:
        top_camps = campaign_df.sort_values("roas", ascending=False).head(5)
        for _, row in top_camps.iterrows():
            c_name = str(row["campaign"])
            c_rev = float(row.get("revenue", 0))
            c_roas = float(row.get("roas", 0))
            rows_html += (
                f'<div class="leader-row">'
                f'<div><div class="leader-name">{c_name}</div>'
                f'<div class="leader-sub">Revenue: {currency}{c_rev:,.0f}</div></div>'
                f'<span class="star-badge">★ {c_roas:.2f}x</span>'
                f'</div>'
            )
    else:
        rows_html = '<div class="leader-sub">No campaign column detected in current dataset.</div>'

    st.markdown(
        f'<div class="saas-card">'
        f'<div class="card-title" style="font-size:15px; color:#0F172A; margin-bottom:12px;">Best Performing Campaigns</div>'
        f'{rows_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


# --- 4-Column Metric Cards Row ---
st.markdown("## Metrics")
m_cols = st.columns(4)
roas_pct = min(100, int((overall_kpis.get("overall_roas", 0) / 6.0) * 100))
ctr_pct = min(100, int((overall_kpis.get("overall_ctr", 0) / 10.0) * 100))
conv_pct = min(100, int((overall_kpis.get("overall_conversion_rate", 0) / 15.0) * 100))
cards_data = [
    {
        "title": "Total Ad Spend",
        "value": f"{currency}{overall_kpis.get('total_spend', 0):,.0f}",
        "badge": f"{int(overall_kpis.get('total_clicks', 0)):,} Clicks",
        "positive": True,
        "sub": f"CPC: {currency}{overall_kpis.get('overall_cpc', 0):,.2f}",
        "pct": profit_margin,
    },
    {
        "title": "Net Profit",
        "value": f"{currency}{overall_kpis.get('overall_net_profit', 0):,.0f}",
        "badge": f"+{overall_kpis.get('overall_roi_pct', 0):.0f}% ROI",
        "positive": overall_kpis.get("overall_net_profit", 0) >= 0,
        "sub": f"AOV: {currency}{overall_kpis.get('overall_aov', 0):,.0f}",
        "pct": roas_pct,
    },
    {
        "title": "Overall CTR",
        "value": f"{overall_kpis.get('overall_ctr', 0):.2f}%",
        "badge": f"Target {min_ctr:.1f}%",
        "positive": overall_kpis.get("overall_ctr", 0) >= min_ctr,
        "sub": f"{int(overall_kpis.get('total_impressions', 0)):,} Impressions",
        "pct": ctr_pct,
    },
    {
        "title": "Conversions",
        "value": f"{int(overall_kpis.get('total_conversions', 0)):,}",
        "badge": f"{overall_kpis.get('overall_conversion_rate', 0):.1f}% CVR",
        "positive": True,
        "sub": f"CPA: {currency}{overall_kpis.get('overall_cpa', 0):,.0f}",
        "pct": conv_pct,
    },
]

for idx, card in enumerate(cards_data):
    pill_cls = "pill-green" if card["positive"] else "pill-red"
    fill_cls = "progress-fill-green" if card["positive"] else "progress-fill-coral"
    m_cols[idx].markdown(
        f"""
        <div class="saas-card">
            <div class="card-title">{card['title']}</div>
            <div class="kpi-row">
                <span class="kpi-value">{card['value']}</span>
                <span class="{pill_cls}">{card['badge']}</span>
            </div>
            <div class="kpi-sub">{card['sub']}</div>
            <div class="progress-wrap">
                <div class="progress-bg">
                    <div class="{fill_cls}" style="width: {card['pct']}%"></div>
                </div>
                <div class="progress-pct">{card['pct']}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
# --- Customer ML Segmentation & PDF Export Section ---
segment_summary: pd.DataFrame | None = None
if {"customer_id", "revenue"}.issubset(enriched_df.columns):
    st.markdown("<h3 style='color:#0F172A; margin-top:16px;'>ML Customer Segmentation (RFM & LTV)</h3>", unsafe_allow_html=True)
    customer_df = compute_rfm_and_ltv(enriched_df)
    if len(customer_df) >= n_clusters:
        segmented_df = segment_customers_kmeans(customer_df, n_clusters=n_clusters)
        segment_summary = summarize_segments(segmented_df)

        seg_left, seg_right = st.columns([1, 1.4])
        with seg_left:
            fig_seg = px.bar(
                segment_summary,
                x="total_segment_revenue",
                y="segment_label",
                orientation="h",
                color="segment_label",
                color_discrete_sequence=["#22C55E", "#86EFAC", "#FDE047", "#FCA5A5"],
            )
            fig_seg.update_layout(
                title=dict(text=f"Revenue by Customer Tier ({currency})", font=dict(size=14, color="#0F172A")),
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=265,
                margin=dict(l=12, r=12, t=40, b=12),
                showlegend=False,
                xaxis_title="",
                yaxis_title="",
            )
            st.plotly_chart(fig_seg, width="stretch")  # type: ignore

        with seg_right:
            seg_rows_html = ""
            for _, r in segment_summary.iterrows():
                seg_name = str(r["segment_label"])
                c_cnt = int(r["customer_count"])
                recency = float(r.get("avg_recency_days", 0))
                freq = float(r.get("avg_frequency", 0))
                avg_ltv = float(r.get("avg_ltv", 0))
                tot_rev = float(r.get("total_segment_revenue", 0))

                pill = (
                    "pill-green"
                    if "Champion" in seg_name or "Loyal" in seg_name
                    else ("star-badge" if "Potential" in seg_name else "pill-red")
                )
                seg_rows_html += (
                    f'<tr style="border-bottom:1px solid #F1F5F9;">'
                    f'<td style="padding:9px 6px;"><span class="{pill}">{seg_name}</span></td>'
                    f'<td style="padding:9px 6px; font-weight:600; color:#0F172A;">{c_cnt}</td>'
                    f'<td style="padding:9px 6px; color:#475569;">{recency:.0f}d</td>'
                    f'<td style="padding:9px 6px; color:#475569;">{freq:.1f}x</td>'
                    f'<td style="padding:9px 6px; font-weight:600; color:#0F172A;">{currency}{avg_ltv:,.0f}</td>'
                    f'<td style="padding:9px 6px; font-weight:700; color:#0F172A;">{currency}{tot_rev:,.0f}</td>'
                    f'</tr>'
                )

            st.markdown(
                f'<div class="saas-card">'
                f'<div class="card-title" style="font-size:15px; color:#0F172A; margin-bottom:10px;">Segment Cohort Breakdown</div>'
                f'<div style="overflow-x:auto;">'
                f'<table style="width:100%; border-collapse:collapse; font-size:12.5px; text-align:left;">'
                f'<thead><tr style="border-bottom:2px solid #E2E8F0; color:#64748B; font-size:11px; text-transform:uppercase;">'
                f'<th style="padding:6px;">Segment</th>'
                f'<th style="padding:6px;">Users</th>'
                f'<th style="padding:6px;">Recency</th>'
                f'<th style="padding:6px;">Freq</th>'
                f'<th style="padding:6px;">Avg LTV</th>'
                f'<th style="padding:6px;">Revenue</th>'
                f'</tr></thead>'
                f'<tbody>{seg_rows_html}</tbody>'
                f'</table></div></div>',
                unsafe_allow_html=True,
            )

            with st.expander("🔍 Click to Inspect & Download Customers by Segment"):
                chosen_tier = st.selectbox(
                    "Select Customer Tier",
                    options=segment_summary["segment_label"].tolist(),
                )
                tier_customers = segmented_df[segmented_df["segment_label"] == chosen_tier].sort_values(
                    "monetary_ltv", ascending=False
                )
                st.dataframe(tier_customers, width="stretch", height=180)  # type: ignore
                tier_slug = str(chosen_tier).lower().replace(" ", "_")
                st.download_button(
                    label=f"📥 Download {chosen_tier} CSV List",
                    data=tier_customers.to_csv(index=False).encode("utf-8"),
                    file_name=f"{tier_slug}_customers.csv",
                    mime="text/csv",
                )



# --- Alerts & Client PDF Export ---
st.markdown("<h3 style='color:#0F172A; margin-top:16px;'>Diagnostic Alerts & Client Audit Export</h3>", unsafe_allow_html=True)
alerts = check_marketing_alerts(overall_kpis, campaign_df=campaign_df, min_roas=min_roas, min_ctr=min_ctr)

alert_col, export_col = st.columns([1.4, 1])

with alert_col:
    alert_rows_html = ""
    if not alerts:
        alert_rows_html = (
            '<div class="leader-row">'
            '<span class="leader-name">All campaigns within target thresholds</span>'
            '<span class="pill-green">HEALTHY</span>'
            '</div>'
        )
    else:
        for alert in alerts:
            badge_cls = "pill-red" if alert.severity == "CRITICAL" else "star-badge"
            alert_rows_html += (
                f'<div class="leader-row">'
                f'<div><div class="leader-name">{alert.scope}</div>'
                f'<div class="leader-sub">{alert.message}</div></div>'
                f'<span class="{badge_cls}">{alert.severity}</span>'
                f'</div>'
            )

    st.markdown(
        f'<div class="saas-card">'
        f'<div class="card-title" style="font-size:15px; color:#0F172A; margin-bottom:10px;">Active Diagnostic Flags</div>'
        f'{alert_rows_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


with export_col:
    with st.container(border=True):
        st.markdown(
            '<div class="card-title" style="font-size:15px; color:#0F172A; margin-bottom:2px;">Export Client Audit Package</div>'
            '<div class="kpi-sub" style="margin-bottom:10px;">Generate a branded PDF, JSON & CSV bundle for client delivery.</div>',
            unsafe_allow_html=True,
        )
        client_name = st.text_input("Client / Brand Name", value="Sample Lagos E-Commerce")
        if st.button("📥 Generate Audit Package", width="stretch"):
            saved = export_marketing_report(
                overall_kpis=overall_kpis,
                alerts=alerts,
                campaign_df=campaign_df,
                segment_summary=segment_summary,
                client_name=client_name,
                currency=currency,
            )
            st.session_state["latest_pdf"] = saved["pdf_report"]
            st.success("Audit package ready!")

        if "latest_pdf" in st.session_state and Path(st.session_state["latest_pdf"]).is_file():
            pdf_file = Path(st.session_state["latest_pdf"])
            st.download_button(
                label="📄 Download Client PDF Report",
                data=pdf_file.read_bytes(),
                file_name=pdf_file.name,
                mime="application/pdf",
                width="stretch",
            )
