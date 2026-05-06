import pandas as pd

from analysis import build_daily_metrics, build_equipment_metrics, build_workflow_metrics


def test_daily_metrics_has_alert_rate() -> None:
    df = pd.DataFrame(
        {
            "event_id": ["1", "2"],
            "event_date": pd.to_datetime(["2026-01-01", "2026-01-01"]).date,
            "packages_processed": [100, 50],
            "downtime_min": [0.0, 10.0],
            "is_alert": [0, 1],
            "is_critical": [0, 1],
            "response_time_min": [0.0, 12.0],
            "cycle_time_sec": [8.0, 10.0],
            "availability_pct": [100.0, 83.3],
        }
    )
    result = build_daily_metrics(df)
    assert round(result.loc[0, "alert_rate"], 4) == 0.5


def test_equipment_metrics_sorts_highest_risk_first() -> None:
    df = pd.DataFrame(
        {
            "area": ["Packing", "Inbound"],
            "equipment_id": ["EQ-PA-001", "EQ-IN-001"],
            "equipment_type": ["Conveyor", "Scanner"],
            "event_id": ["1", "2"],
            "packages_processed": [50, 200],
            "downtime_min": [40.0, 0.0],
            "is_alert": [1, 0],
            "is_critical": [1, 0],
            "response_time_min": [18.0, 0.0],
            "sensor_temperature_c": [70.0, 38.0],
            "vibration_mm_s": [5.1, 2.1],
            "availability_pct": [33.3, 100.0],
        }
    )
    result = build_equipment_metrics(df)
    assert result.iloc[0]["equipment_id"] == "EQ-PA-001"


def test_workflow_metrics_identifies_bottleneck_order() -> None:
    df = pd.DataFrame(
        {
            "workflow_step": ["Pack", "Ship"],
            "event_id": ["1", "2"],
            "packages_processed": [80, 120],
            "downtime_min": [25.0, 2.0],
            "cycle_time_sec": [14.0, 7.0],
            "backlog_packages": [500, 80],
            "is_alert": [1, 0],
        }
    )
    result = build_workflow_metrics(df)
    assert result.iloc[0]["workflow_step"] == "Pack"
