import pandas as pd

from etl_pipeline import clean_operational_data


def test_clean_operational_data_fills_and_clips_values() -> None:
    raw = pd.DataFrame(
        {
            "event_id": ["1"],
            "event_ts": ["2026-01-01 08:00:00"],
            "area": [None],
            "line_id": ["MAG-L1"],
            "equipment_id": ["EQ-PA-001"],
            "equipment_type": ["Conveyor"],
            "workflow_step": ["Pack"],
            "status": ["stopped"],
            "fault_code": ["Jam"],
            "maintenance_action": ["Clear Jam"],
            "packages_processed": [-25],
            "cycle_time_sec": [10.0],
            "downtime_min": [30.0],
            "response_time_min": [15.0],
            "sensor_temperature_c": [48.0],
            "vibration_mm_s": [4.5],
            "energy_kwh": [1.2],
            "backlog_packages": [300],
            "alert_level": ["critical"],
            "is_alert": [1],
        }
    )
    result = clean_operational_data(raw)
    assert result.loc[0, "area"] == "Unknown"
    assert result.loc[0, "packages_processed"] == 0
    assert result.loc[0, "is_critical"] == 1
    assert result.loc[0, "availability_pct"] == 50.0
