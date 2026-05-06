from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from etl_pipeline import run_pipeline
from utils import WAREHOUSE_DIR, configure_logging, read_csv
from warehouse_simulator import SimulationConfig, simulate_warehouse_workflow, summarize_simulation


LOGGER = configure_logging("dashboard")


def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    """Load warehouse outputs and generate them if they are missing."""
    daily_path = WAREHOUSE_DIR / "daily_metrics.csv"
    equipment_path = WAREHOUSE_DIR / "equipment_metrics.csv"
    workflow_path = WAREHOUSE_DIR / "workflow_metrics.csv"
    alert_path = WAREHOUSE_DIR / "alert_log.csv"
    simulation_path = WAREHOUSE_DIR / "workflow_simulation_summary.csv"
    insights_path = WAREHOUSE_DIR / "insights.txt"

    required = [daily_path, equipment_path, workflow_path, alert_path, simulation_path, insights_path]
    if not all(path.exists() for path in required):
        LOGGER.info("Warehouse outputs not found. Running pipeline before loading dashboard.")
        run_pipeline(rows=5000, seed=42)

    daily = read_csv(daily_path)
    equipment = read_csv(equipment_path)
    workflow = read_csv(workflow_path)
    alerts = read_csv(alert_path)
    simulation = read_csv(simulation_path)
    insights = Path(insights_path).read_text(encoding="utf-8").splitlines()
    return daily, equipment, workflow, alerts, simulation, insights


st.set_page_config(page_title="Industry 4.0 Maintenance Dashboard", layout="wide")
st.title("Industry 4.0 Smart Monitoring Dashboard")
st.caption("Maintenance KPIs, automated alerts, workflow visualization, and conveyor optimization for automated meal-kit operations.")

daily_df, equipment_df, workflow_df, alert_df, simulation_df, insight_lines = load_dashboard_data()
daily_df["event_date"] = pd.to_datetime(daily_df["event_date"])

monitoring_tab, simulator_tab, reporting_tab = st.tabs(["Smart Monitoring", "Workflow Simulator", "Reporting Views"])

with monitoring_tab:
    latest = daily_df.sort_values("event_date").iloc[-1]
    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("Packages", f"{int(latest['packages_processed']):,}")
    metric2.metric("Availability", f"{latest['avg_availability_pct']:.1f}%")
    metric3.metric("Critical Alerts", f"{int(latest['critical_alerts'])}")
    metric4.metric("Avg Response", f"{latest['avg_response_time_min']:.1f} min")

    trend_col, asset_col = st.columns((3, 2))
    with trend_col:
        st.plotly_chart(
            px.line(daily_df, x="event_date", y=["packages_processed", "downtime_min"], title="Daily Throughput and Downtime"),
            use_container_width=True,
        )
    with asset_col:
        top_assets = equipment_df.head(12)
        st.plotly_chart(
            px.bar(top_assets, x="equipment_id", y="downtime_min", color="alert_rate", title="Highest Risk Equipment"),
            use_container_width=True,
        )

    st.subheader("Automated Alert Log")
    st.dataframe(alert_df.head(25), use_container_width=True, hide_index=True)

with simulator_tab:
    packages = st.slider("Packages", 200, 2500, 1200, step=100)
    scanner_capacity = st.slider("Scanner capacity / min", 20.0, 55.0, 34.0, step=1.0)
    sorter_capacity = st.slider("Sorter capacity / min", 20.0, 55.0, 31.0, step=1.0)
    packing_capacity = st.slider("Packing capacity / min", 20.0, 55.0, 28.0, step=1.0)
    conveyor_speed = st.slider("Conveyor speed m/s", 0.7, 1.8, 1.15, step=0.05)

    sim_events = simulate_warehouse_workflow(
        SimulationConfig(
            packages=packages,
            scanner_capacity_per_min=scanner_capacity,
            sorter_capacity_per_min=sorter_capacity,
            packing_capacity_per_min=packing_capacity,
            conveyor_speed_mps=conveyor_speed,
        )
    )
    sim_summary = summarize_simulation(sim_events)
    bottleneck = sim_summary.iloc[0]

    sim1, sim2, sim3 = st.columns(3)
    sim1.metric("Bottleneck", bottleneck["station"])
    sim2.metric("P95 Wait", f"{bottleneck['p95_wait_sec']:.1f} sec")
    sim3.metric("Throughput", f"{bottleneck['throughput_per_hour']:.0f} pkg/hr")

    sim_col1, sim_col2 = st.columns(2)
    with sim_col1:
        st.plotly_chart(px.bar(sim_summary, x="station", y="p95_wait_sec", title="Station Wait Time"), use_container_width=True)
    with sim_col2:
        st.plotly_chart(px.bar(sim_summary, x="station", y="throughput_per_hour", title="Station Throughput"), use_container_width=True)

with reporting_tab:
    st.subheader("Workflow Metrics")
    st.plotly_chart(
        px.scatter(
            workflow_df,
            x="avg_cycle_time_sec",
            y="avg_backlog_packages",
            size="downtime_min",
            color="workflow_step",
            title="Workflow Bottleneck Map",
        ),
        use_container_width=True,
    )
    st.dataframe(workflow_df, use_container_width=True, hide_index=True)

    st.subheader("Simulation Summary")
    st.dataframe(simulation_df, use_container_width=True, hide_index=True)

    st.subheader("Generated Insights")
    for line in insight_lines:
        st.markdown(line)
