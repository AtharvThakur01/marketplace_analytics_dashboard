from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
WAREHOUSE_DIR = DATA_DIR / "warehouse"


def configure_logging(name: str) -> logging.Logger:
    """Create a consistent logger for application modules."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger(name)


def ensure_directories() -> None:
    """Create required data directories when they do not exist."""
    for path in (DATA_DIR, RAW_DIR, PROCESSED_DIR, WAREHOUSE_DIR):
        path.mkdir(parents=True, exist_ok=True)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    """Write a DataFrame to CSV with parent directory creation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV file into a DataFrame."""
    return pd.read_csv(path)


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Divide two series safely and avoid divide-by-zero errors."""
    denominator = denominator.replace(0, pd.NA)
    result = numerator / denominator
    return result.infer_objects(copy=False).fillna(0)
