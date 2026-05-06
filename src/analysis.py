from __future__ import annotations

import pandas as pd

from utils import safe_divide


def build_daily_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Create daily maintenance KPIs for monitoring and reporting."""
    daily = (
        df.groupby("event_date", as_index=False)
        .agg(
            events=("event_id", "count"),
            packages_processed=("packages_processed", "sum"),
            downtime_min=("downtime_min", "sum"),
            alerts=("is_alert", "sum"),
            critical_alerts=("is_critical", "sum"),
            avg_response_time_min=("response_time_min", "mean"),
            avg_cycle_time_sec=("cycle_time_sec", "mean"),
            avg_availability_pct=("availability_pct", "mean"),
        )
        .sort_values("event_date")
    )
    daily["alert_rate"] = safe_divide(daily["alerts"], daily["events"])
    daily["packages_per_downtime_min"] = safe_divide(daily["packages_processed"], daily["downtime_min"])
    return daily


def build_equipment_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate equipment reliability and maintenance response metrics."""
    equipment = (
        df.groupby(["area", "equipment_id", "equipment_type"], as_index=False)
        .agg(
            events=("event_id", "count"),
            packages_processed=("packages_processed", "sum"),
            downtime_min=("downtime_min", "sum"),
            alerts=("is_alert", "sum"),
            critical_alerts=("is_critical", "sum"),
            avg_response_time_min=("response_time_min", "mean"),
            avg_temperature_c=("sensor_temperature_c", "mean"),
            avg_vibration_mm_s=("vibration_mm_s", "mean"),
            avg_availability_pct=("availability_pct", "mean"),
        )
        .sort_values(["critical_alerts", "downtime_min"], ascending=False)
    )
    equipment["alert_rate"] = safe_divide(equipment["alerts"], equipment["events"])
    return equipment


def build_workflow_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize workflow steps so bottlenecks can be compared across the operation."""
    workflow = (
        df.groupby("workflow_step", as_index=False)
        .agg(
            events=("event_id", "count"),
            packages_processed=("packages_processed", "sum"),
            downtime_min=("downtime_min", "sum"),
            avg_cycle_time_sec=("cycle_time_sec", "mean"),
            avg_backlog_packages=("backlog_packages", "mean"),
            alerts=("is_alert", "sum"),
        )
    )
    workflow["alert_rate"] = safe_divide(workflow["alerts"], workflow["events"])
    workflow["throughput_per_event"] = safe_divide(workflow["packages_processed"], workflow["events"])
    return workflow.sort_values(["downtime_min", "avg_backlog_packages"], ascending=False)


def build_alert_log(df: pd.DataFrame) -> pd.DataFrame:
    """Return the latest actionable alerts for maintenance review."""
    columns = [
        "event_ts",
        "area",
        "line_id",
        "equipment_id",
        "equipment_type",
        "fault_code",
        "alert_level",
        "downtime_min",
        "response_time_min",
        "maintenance_action",
    ]
    return df.loc[df["is_alert"] == 1, columns].sort_values(["event_ts", "alert_level"], ascending=False)


def generate_insights(daily: pd.DataFrame, equipment: pd.DataFrame, workflow: pd.DataFrame) -> list[str]:
    """Produce concise operational insights for maintenance and CIP discussions."""
    insights: list[str] = []

    if not daily.empty:
        latest = daily.iloc[-1]
        insights.append(
            f"Latest day processed {int(latest['packages_processed']):,} packages with {latest['avg_availability_pct']:.1f}% average availability and {int(latest['critical_alerts'])} critical alerts."
        )

    if not equipment.empty:
        risk = equipment.iloc[0]
        insights.append(
            f"{risk['equipment_id']} in {risk['area']} is the highest risk asset, with {risk['downtime_min']:.1f} downtime minutes and {int(risk['critical_alerts'])} critical alerts."
        )

    if not workflow.empty:
        bottleneck = workflow.iloc[0]
        insights.append(
            f"{bottleneck['workflow_step']} is the current workflow bottleneck by downtime and backlog, making it a strong candidate for a CIP workshop."
        )

    return insights
