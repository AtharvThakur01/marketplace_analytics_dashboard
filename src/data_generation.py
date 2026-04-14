from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from utils import RAW_DIR, configure_logging, ensure_directories, write_csv


LOGGER = configure_logging("data_generation")

CHANNELS = ["Organic", "Paid Search", "Social", "Email", "Affiliate", "Direct"]
DEVICE_TYPES = ["mobile", "desktop", "tablet"]
CATEGORIES = ["Electronics", "Home", "Fashion", "Beauty", "Sports", "Books"]
EVENT_TYPES = ["view", "add_to_cart", "checkout", "purchase"]


@dataclass
class GenerationConfig:
    rows: int = 5000
    seed: int = 42


def generate_marketplace_data(config: GenerationConfig) -> pd.DataFrame:
    """Generate synthetic marketplace event-level data for the MVP."""
    rng = np.random.default_rng(config.seed)
    start_date = pd.Timestamp.today().normalize() - pd.Timedelta(days=89)

    event_dates = start_date + pd.to_timedelta(rng.integers(0, 90, size=config.rows), unit="D")
    event_types = rng.choice(EVENT_TYPES, size=config.rows, p=[0.55, 0.22, 0.13, 0.10])
    unit_price = np.round(np.clip(rng.normal(85, 40, size=config.rows), 8, 450), 2)
    quantity = np.where(event_types == "purchase", rng.integers(1, 4, size=config.rows), 0)
    revenue = np.where(event_types == "purchase", np.round(unit_price * quantity, 2), 0.0)

    df = pd.DataFrame(
        {
            "event_id": [f"EVT-{i:07d}" for i in range(1, config.rows + 1)],
            "event_date": pd.to_datetime(event_dates),
            "user_id": rng.integers(1000, 9999, size=config.rows),
            "seller_id": rng.integers(200, 450, size=config.rows),
            "product_id": rng.integers(10000, 14000, size=config.rows),
            "session_id": [f"SES-{i:06d}" for i in rng.integers(1, max(config.rows // 2, 2), size=config.rows)],
            "channel": rng.choice(CHANNELS, size=config.rows, p=[0.24, 0.22, 0.15, 0.14, 0.08, 0.17]),
            "device_type": rng.choice(DEVICE_TYPES, size=config.rows, p=[0.62, 0.30, 0.08]),
            "category": rng.choice(CATEGORIES, size=config.rows),
            "event_type": event_types,
            "unit_price": unit_price,
            "quantity": quantity,
            "revenue": revenue,
            "is_refund": rng.choice([0, 1], size=config.rows, p=[0.95, 0.05]),
        }
    )

    # Add a small amount of noise so cleaning has a real job to do.
    if len(df) >= 10:
        sample_index = df.sample(10, random_state=config.seed).index
        df.loc[sample_index[:5], "channel"] = None
        df.loc[sample_index[5:], "unit_price"] = -10

    LOGGER.info("Generated %s synthetic marketplace rows", len(df))
    return df


def save_raw_dataset(df: pd.DataFrame, output_path: str | None = None) -> pd.DataFrame:
    """Persist the generated raw dataset and return it unchanged."""
    ensure_directories()
    target = RAW_DIR / "marketplace_events.csv" if output_path is None else Path(output_path)
    write_csv(df, target)
    LOGGER.info("Saved raw dataset to %s", target)
    return df


def create_and_save_raw_dataset(rows: int = 5000, seed: int = 42, output_path: str | None = None) -> pd.DataFrame:
    """Convenience entry point used by the ETL pipeline."""
    dataset = generate_marketplace_data(GenerationConfig(rows=rows, seed=seed))
    return save_raw_dataset(dataset, output_path=output_path)
