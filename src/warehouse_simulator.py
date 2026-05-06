from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


STATIONS = ["Inbound", "Induction", "Scanner", "Sorter", "Packing", "Dispatch"]


@dataclass
class SimulationConfig:
    packages: int = 1200
    seed: int = 42
    arrival_rate_per_min: float = 38.0
    conveyor_speed_mps: float = 1.15
    scanner_capacity_per_min: float = 34.0
    sorter_capacity_per_min: float = 31.0
    packing_capacity_per_min: float = 28.0


def simulate_warehouse_workflow(config: SimulationConfig) -> pd.DataFrame:
    """Simulate package flow through conveyor-based warehouse operations."""
    rng = np.random.default_rng(config.seed)
    capacities = {
        "Inbound": config.arrival_rate_per_min,
        "Induction": config.arrival_rate_per_min * 0.95,
        "Scanner": config.scanner_capacity_per_min,
        "Sorter": config.sorter_capacity_per_min,
        "Packing": config.packing_capacity_per_min,
        "Dispatch": config.packing_capacity_per_min * 1.08,
    }
    travel_seconds = {
        "Inbound": 12 / config.conveyor_speed_mps,
        "Induction": 18 / config.conveyor_speed_mps,
        "Scanner": 10 / config.conveyor_speed_mps,
        "Sorter": 22 / config.conveyor_speed_mps,
        "Packing": 14 / config.conveyor_speed_mps,
        "Dispatch": 16 / config.conveyor_speed_mps,
    }
    station_available_at = {station: 0.0 for station in STATIONS}
    package_arrival_at = np.cumsum(rng.exponential(60 / config.arrival_rate_per_min, config.packages))

    rows: list[dict] = []
    for package_idx, first_arrival in enumerate(package_arrival_at, start=1):
        ready_at = float(first_arrival)
        for station in STATIONS:
            service_seconds = max(0.8, rng.normal(60 / capacities[station], 0.35))
            start_at = max(ready_at, station_available_at[station])
            wait_seconds = start_at - ready_at
            finish_at = start_at + service_seconds + travel_seconds[station]
            station_available_at[station] = finish_at
            ready_at = finish_at
            rows.append(
                {
                    "package_id": f"PKG-{package_idx:05d}",
                    "station": station,
                    "start_sec": round(start_at, 2),
                    "finish_sec": round(finish_at, 2),
                    "wait_sec": round(wait_seconds, 2),
                    "service_sec": round(service_seconds, 2),
                    "travel_sec": round(travel_seconds[station], 2),
                    "queue_length_estimate": int(wait_seconds // max(service_seconds, 1)),
                }
            )

    return pd.DataFrame(rows)


def summarize_simulation(events: pd.DataFrame) -> pd.DataFrame:
    """Build station-level reporting views for bottleneck analysis."""
    summary = (
        events.groupby("station", as_index=False)
        .agg(
            packages=("package_id", "nunique"),
            avg_wait_sec=("wait_sec", "mean"),
            p95_wait_sec=("wait_sec", lambda series: series.quantile(0.95)),
            avg_service_sec=("service_sec", "mean"),
            avg_queue_length=("queue_length_estimate", "mean"),
            last_finish_sec=("finish_sec", "max"),
        )
    )
    summary["throughput_per_hour"] = summary["packages"] / (summary["last_finish_sec"] / 3600)
    summary["bottleneck_score"] = summary["p95_wait_sec"] + summary["avg_queue_length"] * 10
    return summary.sort_values("bottleneck_score", ascending=False)
