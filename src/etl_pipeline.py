from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from analysis import build_channel_metrics, build_daily_metrics, build_funnel_metrics, generate_insights
from data_generation import create_and_save_raw_dataset
from utils import PROCESSED_DIR, RAW_DIR, WAREHOUSE_DIR, configure_logging, ensure_directories, read_csv, write_csv


LOGGER = configure_logging("etl_pipeline")


def clean_marketplace_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and clean the raw event data."""
    cleaned = df.copy()
    cleaned["event_date"] = pd.to_datetime(cleaned["event_date"])
    cleaned["channel"] = cleaned["channel"].fillna("Unknown")
    cleaned["unit_price"] = cleaned["unit_price"].clip(lower=0)
    cleaned["quantity"] = cleaned["quantity"].fillna(0).astype(int)
    cleaned["revenue"] = cleaned["revenue"].fillna(0).clip(lower=0)
    cleaned["is_refund"] = cleaned["is_refund"].fillna(0).astype(int)
    cleaned["is_purchase"] = (cleaned["event_type"] == "purchase").astype(int)
    cleaned["refund_amount"] = cleaned["revenue"] * cleaned["is_refund"] * 0.5
    cleaned["net_revenue"] = cleaned["revenue"] - cleaned["refund_amount"]
    cleaned = cleaned.drop_duplicates(subset=["event_id"])
    return cleaned


def run_pipeline(
    rows: int = 5000,
    seed: int = 42,
    raw_path: str | None = None,
    processed_path: str | None = None,
    warehouse_path: str | None = None,
) -> dict[str, Path]:
    """Run the full MVP pipeline and persist outputs."""
    ensure_directories()
    raw_target = Path(raw_path) if raw_path else RAW_DIR / "marketplace_events.csv"
    processed_target = Path(processed_path) if processed_path else PROCESSED_DIR / "marketplace_events_clean.csv"
    warehouse_dir = Path(warehouse_path) if warehouse_path else WAREHOUSE_DIR

    raw_df = create_and_save_raw_dataset(rows=rows, seed=seed, output_path=str(raw_target))
    clean_df = clean_marketplace_data(raw_df)
    write_csv(clean_df, processed_target)
    LOGGER.info("Saved cleaned dataset to %s", processed_target)

    daily_metrics = build_daily_metrics(clean_df)
    channel_metrics = build_channel_metrics(clean_df)
    funnel_metrics = build_funnel_metrics(clean_df)
    insights = generate_insights(daily_metrics, channel_metrics, funnel_metrics)

    warehouse_dir.mkdir(parents=True, exist_ok=True)
    daily_path = warehouse_dir / "daily_metrics.csv"
    channel_path = warehouse_dir / "channel_metrics.csv"
    funnel_path = warehouse_dir / "funnel_metrics.csv"
    insights_path = warehouse_dir / "insights.txt"

    write_csv(daily_metrics, daily_path)
    write_csv(channel_metrics, channel_path)
    write_csv(funnel_metrics, funnel_path)
    insights_path.write_text("\n".join(f"- {line}" for line in insights), encoding="utf-8")

    LOGGER.info("Pipeline complete. Outputs written to %s", warehouse_dir)
    return {
        "raw": raw_target,
        "processed": processed_target,
        "daily": daily_path,
        "channel": channel_path,
        "funnel": funnel_path,
        "insights": insights_path,
    }


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the ETL runner."""
    parser = argparse.ArgumentParser(description="Run the Marketplace Analytics MVP ETL pipeline.")
    parser.add_argument("--rows", type=int, default=5000, help="Number of marketplace rows to simulate.")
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
