from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from marketplace_analytics.config import get_config
from marketplace_analytics.pipelines.etl import MarketplaceETLPipeline
from marketplace_analytics.utils.io import read_dataset


st.set_page_config(page_title="Marketplace Analytics Dashboard", layout="wide")


@st.cache_data(show_spinner=False)
def load_or_build() -> dict[str, pd.DataFrame]:
    config = get_config()
    warehouse = config.paths.warehouse_dir
    required = [
        warehouse / "daily_kpis.parquet",
        warehouse / "channel_performance.parquet",
        warehouse / "seller_performance.parquet",
        warehouse / "user_cohorts.parquet",
        warehouse / "funnel.parquet",
        warehouse / "quality_report.parquet",
        warehouse / "insights.csv",
    ]
    if not all(path.exists() or path.with_suffix(".csv").exists() for path in required):
        MarketplaceETLPipeline(config).run()
    return {
        "daily_kpis": read_dataset(warehouse / "daily_kpis.parquet"),
        "channel_performance": read_dataset(warehouse / "channel_performance.parquet"),
        "seller_performance": read_dataset(warehouse / "seller_performance.parquet"),
        "user_cohorts": read_dataset(warehouse / "user_cohorts.parquet"),
        "funnel": read_dataset(warehouse / "funnel.parquet"),
        "quality_report": read_dataset(warehouse / "quality_report.parquet"),
        "insights": read_dataset(warehouse / "insights.csv"),
    }


data = load_or_build()
daily_kpis = data["daily_kpis"]
channel = data["channel_performance"]
sellers = data["seller_performance"]
cohorts = data["user_cohorts"]
funnel = data["funnel"]
quality = data["quality_report"]
insights = data["insights"]

st.title("Marketplace Analytics Dashboard")
st.caption("Synthetic marketplace data, production-style ETL, user behavior analytics, and executive insights.")

latest = daily_kpis.sort_values("date").iloc[-1]
col1, col2, col3, col4 = st.columns(4)
col1.metric("Net Revenue", f"${latest['net_revenue']:,.0f}")
col2.metric("Orders", f"{int(latest['orders']):,}")
col3.metric("Conversion Rate", f"{latest['conversion_rate']:.2%}")
col4.metric("Refund Rate", f"{latest['refund_rate']:.2%}")

trend_col, mix_col = st.columns((2, 1))
with trend_col:
    st.plotly_chart(px.line(daily_kpis, x="date", y=["net_revenue", "gross_revenue"], title="Revenue Trend"), use_container_width=True)
with mix_col:
    st.plotly_chart(px.pie(channel, names="channel", values="net_revenue", title="Revenue Mix by Channel"), use_container_width=True)

st.subheader("User Behavior")
behavior_col1, behavior_col2 = st.columns(2)
with behavior_col1:
    st.plotly_chart(px.bar(funnel, x="stage", y="users", title="Behavior Funnel"), use_container_width=True)
with behavior_col2:
    st.plotly_chart(
        px.bar(channel.sort_values("conversion_rate"), x="channel", y="conversion_rate", color="channel", title="Channel Conversion"),
        use_container_width=True,
    )

st.subheader("Marketplace Performance")
perf_col1, perf_col2 = st.columns(2)
with perf_col1:
    st.dataframe(channel[["channel", "sessions", "orders", "net_revenue", "conversion_rate"]], use_container_width=True, hide_index=True)
with perf_col2:
    st.dataframe(
        sellers[["seller_id", "seller_tier", "net_revenue", "orders", "refund_rate", "avg_fulfillment_days"]].head(12),
        use_container_width=True,
        hide_index=True,
    )

st.subheader("Cohort Revenue")
cohort_pivot = cohorts.pivot_table(index="cohort_month", columns="cohort_index", values="net_revenue", aggfunc="sum").fillna(0)
st.plotly_chart(px.imshow(cohort_pivot, aspect="auto", color_continuous_scale="Tealgrn", title="Cohort Revenue Heatmap"), use_container_width=True)

st.subheader("Generated Insights")
for insight in insights["insight"].tolist():
    st.markdown(f"- {insight}")

with st.expander("Data Quality Report"):
    st.dataframe(quality, use_container_width=True, hide_index=True)
