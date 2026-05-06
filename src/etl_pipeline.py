from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from analysis import build_alert_log, build_daily_metrics, build_equipment_metrics, build_workflow_metrics, generate_insights
from data_generation import create_and_save_raw_dataset
from warehouse_simulator import SimulationConfig, simulate_warehouse_workflow, summarize_simulation
from utils import PROCESSED_DIR, RAW_DIR, WAREHOUSE_DIR, configure_logging, write_csv


LOGGER = configure_logging("etl_pipeline")


def clean_operational_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and clean raw maintenance monitoring data."""
    cleaned = df.copy()
    cleaned["event_ts"] = pd.to_datetime(cleaned["event_ts"])
    cleaned["event_date"] = cleaned["event_ts"].dt.date
    cleaned["area"] = cleaned["area"].fillna("Unknown")
    cleaned["packages_processed"] = cleaned["packages_processed"].fillna(0).clip(lower=0).astype(int)
    cleaned["downtime_min"] = cleaned["downtime_min"].fillna(0).clip(lower=0)
    cleaned["response_time_min"] = cleaned["response_time_min"].fillna(0).clip(lower=0)
    cleaned["cycle_time_sec"] = cleaned["cycle_time_sec"].fillna(cleaned["cycle_time_sec"].median()).clip(lower=0)
    cleaned["sensor_temperature_c"] = cleaned["sensor_temperature_c"].fillna(cleaned["sensor_temperature_c"].median()).clip(lower=0)
    cleaned["vibration_mm_s"] = cleaned["vibration_mm_s"].fillna(cleaned["vibration_mm_s"].median()).clip(lower=0)
    cleaned["backlog_packages"] = cleaned["backlog_packages"].fillna(0).clip(lower=0).astype(int)
    cleaned["is_alert"] = cleaned["is_alert"].fillna(0).astype(int)
    cleaned["is_critical"] = (cleaned["alert_level"] == "critical").astype(int)
    cleaned["is_downtime"] = (cleaned["downtime_min"] > 0).astype(int)
    cleaned["availability_pct"] = (100 - (cleaned["downtime_min"] / 60 * 100)).clip(lower=0, upper=100)
    cleaned = cleaned.drop_duplicates(subset=["event_id"])
    return cleaned


def run_pipeline(
    rows: int = 5000,
    seed: int = 42,
    raw_path: str | None = None,
    processed_path: str | None = None,
    warehouse_path: str | None = None,
) -> dict[str, Path]:
    """Run the full Industry 4.0 monitoring and workflow optimization pipeline."""
    raw_target = Path(raw_path) if raw_path else RAW_DIR / "maintenance_events.csv"
    processed_target = Path(processed_path) if processed_path else PROCESSED_DIR / "maintenance_events_clean.csv"
    warehouse_dir = Path(warehouse_path) if warehouse_path else WAREHOUSE_DIR

    raw_df = create_and_save_raw_dataset(rows=rows, seed=seed, output_path=str(raw_target))
    clean_df = clean_operational_data(raw_df)
    write_csv(clean_df, processed_target)
    LOGGER.info("Saved cleaned dataset to %s", processed_target)

    daily_metrics = build_daily_metrics(clean_df)
    equipment_metrics = build_equipment_metrics(clean_df)
    workflow_metrics = build_workflow_metrics(clean_df)
    alert_log = build_alert_log(clean_df)
    simulation_events = simulate_warehouse_workflow(SimulationConfig(seed=seed))
    simulation_summary = summarize_simulation(simulation_events)
    insights = generate_insights(daily_metrics, equipment_metrics, workflow_metrics)

    warehouse_dir.mkdir(parents=True, exist_ok=True)
    daily_path = warehouse_dir / "daily_metrics.csv"
    equipment_path = warehouse_dir / "equipment_metrics.csv"
    workflow_path = warehouse_dir / "workflow_metrics.csv"
    alert_path = warehouse_dir / "alert_log.csv"
    simulation_path = warehouse_dir / "workflow_simulation.csv"
    simulation_summary_path = warehouse_dir / "workflow_simulation_summary.csv"
    insights_path = warehouse_dir / "insights.txt"

    write_csv(daily_metrics, daily_path)
    write_csv(equipment_metrics, equipment_path)
    write_csv(workflow_metrics, workflow_path)
    write_csv(alert_log, alert_path)
    write_csv(simulation_events, simulation_path)
    write_csv(simulation_summary, simulation_summary_path)
    insights_path.write_text("\n".join(f"- {line}" for line in insights), encoding="utf-8")

    LOGGER.info("Pipeline complete. Outputs written to %s", warehouse_dir)
    return {
        "raw": raw_target,
        "processed": processed_target,
        "daily": daily_path,
        "equipment": equipment_path,
        "workflow": workflow_path,
        "alerts": alert_path,
        "simulation": simulation_path,
        "simulation_summary": simulation_summary_path,
        "insights": insights_path,
    }


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the ETL runner."""
    parser = argparse.ArgumentParser(description="Run the HelloFresh-style maintenance monitoring ETL pipeline.")
    parser.add_argument("--rows", type=int, default=5000, help="Number of monitoring rows to simulate.")
    parser.add_argument("--seed", type=int, default=42, help="Seed for reproducible synthetic data.")
    parser.add_argument("--raw-path", type=str, default=None, help="Optional custom output path for raw data.")
    parser.add_argument("--processed-path", type=str, default=None, help="Optional custom output path for cleaned data.")
    parser.add_argument("--warehouse-path", type=str, default=None, help="Optional custom output directory for analytics outputs.")
    return parser.parse_args()


def main() -> None:
    """CLI entry point for pipeline execution."""
    args = parse_args()
    outputs = run_pipeline(
        rows=args.rows,
        seed=args.seed,
        raw_path=args.raw_path,
        processed_path=args.processed_path,
        warehouse_path=args.warehouse_path,
    )
    LOGGER.info("Created files: %s", outputs)


if __name__ == "__main__":
    main()
