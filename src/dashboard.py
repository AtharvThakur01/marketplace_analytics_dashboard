from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from etl_pipeline import run_pipeline
from utils import WAREHOUSE_DIR, configure_logging, read_csv


LOGGER = configure_logging("dashboard")


def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    """Load warehouse outputs and generate them if they are missing."""
    daily_path = WAREHOUSE_DIR / "daily_metrics.csv"
    channel_path = WAREHOUSE_DIR / "channel_metrics.csv"
    funnel_path = WAREHOUSE_DIR / "funnel_metrics.csv"
    insights_path = WAREHOUSE_DIR / "insights.txt"

    required = [daily_path, channel_path, funnel_path, insights_path]
    if not all(path.exists() for path in required):
        LOGGER.info("Warehouse outputs not found. Running pipeline before loading dashboard.")
        run_pipeline(rows=5000, seed=42)

    daily = read_csv(daily_path)
    channel = read_csv(channel_path)
    funnel = read_csv(funnel_path)
    insights = Path(insights_path).read_text(encoding="utf-8").splitlines()
    return daily, channel, funnel, insights


st.set_page_config(page_title="Marketplace Analytics Dashboard", layout="wide")
st.title("Marketplace Analytics Dashboard")
st.caption("Synthetic marketplace analytics MVP with ETL, behavioral analysis, and business reporting.")

daily_df, channel_df, funnel_df, insight_lines = load_dashboard_data()
daily_df["event_date"] = pd.to_datetime(daily_df["event_date"])

latest = daily_df.sort_values("event_date").iloc[-1]
metric1, metric2, metric3 = st.columns(3)
metric1.metric("Revenue", f"${latest['revenue']:,.0f}")
metric2.metric("Sessions", f"{int(latest['sessions']):,}")
metric3.metric("Conversion Rate", f"{latest['conversion_rate']:.2%}")

left, right = st.columns(2)
with left:
    st.plotly_chart(px.line(daily_df, x="event_date", y="revenue", title="Daily Revenue"), use_container_width=True)
with right:
    st.plotly_chart(px.bar(channel_df, x="channel", y="revenue", title="Revenue by Channel", color="channel"), use_container_width=True)

st.subheader("Funnel Performance")
st.plotly_chart(px.bar(funnel_df, x="stage", y="users", title="User Funnel"), use_container_width=True)

st.subheader("Channel Metrics")
st.dataframe(channel_df, use_container_width=True, hide_index=True)

st.subheader("Generated Insights")
for line in insight_lines:
    st.markdown(line)
