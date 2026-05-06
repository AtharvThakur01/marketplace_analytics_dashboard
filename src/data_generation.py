from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from utils import RAW_DIR, configure_logging, ensure_directories, write_csv


LOGGER = configure_logging("data_generation")

AREAS = ["Inbound", "Picking", "Kitting", "Packing", "Dispatch"]
EQUIPMENT_TYPES = ["Conveyor", "Scanner", "Labeler", "Sorter", "Lift Gate"]
WORKFLOW_STEPS = ["Receive", "Route", "Pick", "Kit", "Pack", "Ship"]
STATUSES = ["running", "warning", "stopped", "maintenance"]
FAULT_CODES = ["None", "Jam", "Sensor Drift", "Motor Heat", "Scanner Miss", "Belt Slip"]
MAINTENANCE_ACTIONS = ["None", "Reset", "Clear Jam", "Sensor Clean", "Belt Tension", "Escalate"]


@dataclass
class GenerationConfig:
    rows: int = 5000
    seed: int = 42


def generate_maintenance_data(config: GenerationConfig) -> pd.DataFrame:
    """Generate synthetic Industry 4.0 monitoring data for automated warehouse equipment."""
    rng = np.random.default_rng(config.seed)
    start_ts = pd.Timestamp.today().normalize() - pd.Timedelta(days=29)
    event_ts = start_ts + pd.to_timedelta(rng.integers(0, 30 * 24 * 60, size=config.rows), unit="m")

    areas = rng.choice(AREAS, size=config.rows, p=[0.18, 0.20, 0.24, 0.25, 0.13])
    equipment_types = rng.choice(EQUIPMENT_TYPES, size=config.rows, p=[0.42, 0.18, 0.14, 0.18, 0.08])
    statuses = rng.choice(STATUSES, size=config.rows, p=[0.77, 0.14, 0.05, 0.04])
    fault_codes = np.where(
        statuses == "running",
        "None",
        rng.choice(FAULT_CODES[1:], size=config.rows, p=[0.34, 0.18, 0.18, 0.15, 0.15]),
    )

    base_packages = rng.normal(780, 180, size=config.rows)
    status_factor = np.select(
        [statuses == "running", statuses == "warning", statuses == "maintenance", statuses == "stopped"],
        [1.0, 0.78, 0.42, 0.08],
        default=1.0,
    )
    packages_processed = np.round(np.clip(base_packages * status_factor, 0, 1200)).astype(int)
    downtime_min = np.round(
        np.select(
            [statuses == "running", statuses == "warning", statuses == "maintenance", statuses == "stopped"],
            [rng.uniform(0, 2, config.rows), rng.uniform(2, 12, config.rows), rng.uniform(10, 45, config.rows), rng.uniform(25, 90, config.rows)],
            default=0,
        ),
        1,
    )
    response_time_min = np.round(np.where(statuses == "running", 0, rng.gamma(2.4, 5.5, config.rows)), 1)
    vibration = np.round(np.clip(rng.normal(2.4, 0.6, config.rows) + (statuses != "running") * rng.uniform(0.5, 2.8, config.rows), 0.5, 8.0), 2)
    temperature = np.round(np.clip(rng.normal(42, 6, config.rows) + (fault_codes == "Motor Heat") * rng.uniform(9, 20, config.rows), 25, 85), 1)
    cycle_time = np.round(np.clip(rng.normal(8.5, 1.8, config.rows) + downtime_min / 18, 3.5, 22), 2)

    df = pd.DataFrame(
        {
            "event_id": [f"OPS-{i:07d}" for i in range(1, config.rows + 1)],
            "event_ts": pd.to_datetime(event_ts),
            "area": areas,
            "line_id": [f"MAG-L{line}" for line in rng.integers(1, 7, size=config.rows)],
            "equipment_id": [f"EQ-{area[:2].upper()}-{num:03d}" for area, num in zip(areas, rng.integers(1, 24, size=config.rows), strict=False)],
            "equipment_type": equipment_types,
            "workflow_step": rng.choice(WORKFLOW_STEPS, size=config.rows),
            "status": statuses,
            "fault_code": fault_codes,
            "maintenance_action": np.where(statuses == "running", "None", rng.choice(MAINTENANCE_ACTIONS[1:], size=config.rows)),
            "packages_processed": packages_processed,
            "cycle_time_sec": cycle_time,
            "downtime_min": downtime_min,
            "response_time_min": response_time_min,
            "sensor_temperature_c": temperature,
            "vibration_mm_s": vibration,
            "energy_kwh": np.round(np.clip(packages_processed * rng.normal(0.018, 0.004, config.rows), 0, 32), 2),
            "backlog_packages": np.round(np.clip(rng.normal(180, 80, config.rows) + downtime_min * 8, 0, 900)).astype(int),
        }
    )
    df["alert_level"] = np.select(
        [
            (df["status"] == "stopped") | (df["response_time_min"] > 25),
            (df["status"] == "maintenance") | (df["downtime_min"] > 15),
            (df["status"] == "warning") | (df["vibration_mm_s"] > 4.2),
        ],
        ["critical", "high", "medium"],
        default="normal",
    )
    df["is_alert"] = (df["alert_level"] != "normal").astype(int)

    if len(df) >= 10:
        sample_index = df.sample(10, random_state=config.seed).index
        df.loc[sample_index[:5], "area"] = None
        df.loc[sample_index[5:], "packages_processed"] = -25

    LOGGER.info("Generated %s synthetic maintenance monitoring rows", len(df))
    return df


def save_raw_dataset(df: pd.DataFrame, output_path: str | None = None) -> pd.DataFrame:
    """Persist the generated raw dataset and return it unchanged."""
    ensure_directories()
    target = RAW_DIR / "maintenance_events.csv" if output_path is None else Path(output_path)
    write_csv(df, target)
    LOGGER.info("Saved raw dataset to %s", target)
    return df


def create_and_save_raw_dataset(rows: int = 5000, seed: int = 42, output_path: str | None = None) -> pd.DataFrame:
    """Convenience entry point used by the ETL pipeline."""
    dataset = generate_maintenance_data(GenerationConfig(rows=rows, seed=seed))
    return save_raw_dataset(dataset, output_path=output_path)
