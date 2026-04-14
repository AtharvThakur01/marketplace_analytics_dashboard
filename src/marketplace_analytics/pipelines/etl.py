from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from marketplace_analytics.analytics.insights import InsightGenerator
from marketplace_analytics.analytics.metrics import MetricsBuilder
from marketplace_analytics.config import AppConfig
from marketplace_analytics.data.cleaning import DataCleaner
from marketplace_analytics.data.simulator import MarketplaceSimulator
from marketplace_analytics.utils.io import write_dataset


@dataclass(slots=True)
class ETLArtifacts:
    daily_kpis: pd.DataFrame
    channel_performance: pd.DataFrame
    seller_performance: pd.DataFrame
    user_cohorts: pd.DataFrame
    funnel: pd.DataFrame
    quality_report: pd.DataFrame
    insights: list[str]


class MarketplaceETLPipeline:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.simulator = MarketplaceSimulator(config.simulation)
        self.cleaner = DataCleaner()
        self.metrics = MetricsBuilder()
        self.insights = InsightGenerator()

    def run(self) -> ETLArtifacts:
        raw = self.simulator.build()
        self._persist_raw(raw)
        silver = self.cleaner.clean(raw)
        self._persist_silver(silver)
        daily_kpis = self.metrics.build_daily_kpis(silver.sessions, silver.orders, silver.refunds)
        channel_performance = self.metrics.build_channel_performance(silver.sessions, silver.orders)
        seller_performance = self.metrics.build_seller_performance(silver.sellers, silver.orders, silver.refunds)
        user_cohorts = self.metrics.build_user_cohorts(silver.users, silver.orders)
        funnel = self.metrics.build_funnel(silver.events)
        insights = self.insights.generate(daily_kpis, channel_performance, seller_performance)
        self._persist_gold(
            daily_kpis=daily_kpis,
            channel_performance=channel_performance,
            seller_performance=seller_performance,
            user_cohorts=user_cohorts,
            funnel=funnel,
            quality_report=silver.quality_report,
            insights=insights,
        )
        return ETLArtifacts(daily_kpis, channel_performance, seller_performance, user_cohorts, funnel, silver.quality_report, insights)

    def _persist_raw(self, raw) -> None:
        for name in ("users", "sellers", "products", "sessions", "events", "orders", "refunds"):
            write_dataset(getattr(raw, name), self.config.paths.raw_dir / f"{name}.csv")

    def _persist_silver(self, silver) -> None:
        for name in ("users", "sellers", "products", "sessions", "events", "orders", "refunds", "quality_report"):
            write_dataset(getattr(silver, name), self.config.paths.processed_dir / f"{name}.parquet")

    def _persist_gold(self, **frames) -> None:
        for name, value in frames.items():
            if name == "insights":
                write_dataset(pd.DataFrame({"insight": value}), self.config.paths.warehouse_dir / "insights.csv")
                continue
            write_dataset(value, self.config.paths.warehouse_dir / f"{name}.parquet")
