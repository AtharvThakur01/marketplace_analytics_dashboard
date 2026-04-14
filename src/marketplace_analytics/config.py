from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


ROOT_DIR = Path(__file__).resolve().parents[2]


class PathsConfig(BaseModel):
    raw_dir: Path = ROOT_DIR / "data" / "raw"
    processed_dir: Path = ROOT_DIR / "data" / "processed"
    warehouse_dir: Path = ROOT_DIR / "data" / "warehouse"


class SimulationConfig(BaseModel):
    seed: int = 42
    user_count: int = 8000
    seller_count: int = 220
    product_count: int = 3500
    days: int = 180
    daily_sessions_range: tuple[int, int] = (900, 1800)
    refund_rate: float = Field(default=0.08, ge=0.0, le=0.30)


class AppConfig(BaseModel):
    paths: PathsConfig = PathsConfig()
    simulation: SimulationConfig = SimulationConfig()


def get_config() -> AppConfig:
    return AppConfig()
