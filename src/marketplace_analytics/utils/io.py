from __future__ import annotations

from pathlib import Path

import pandas as pd


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_dataset(df: pd.DataFrame, path: Path, index: bool = False) -> None:
    ensure_directory(path.parent)
    if path.suffix == ".csv":
        df.to_csv(path, index=index)
        return
    if path.suffix == ".parquet":
        try:
            df.to_parquet(path, index=index)
        except ImportError:
            fallback = path.with_suffix(".csv")
            df.to_csv(fallback, index=index)
        return
    raise ValueError(f"Unsupported file extension for {path}")


def read_dataset(path: Path) -> pd.DataFrame:
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".parquet":
        if path.exists():
            try:
                return pd.read_parquet(path)
            except ImportError:
                pass
        fallback = path.with_suffix(".csv")
        if fallback.exists():
            return pd.read_csv(fallback)
        raise FileNotFoundError(f"Neither {path} nor {fallback} exists")
    raise ValueError(f"Unsupported file extension for {path}")
