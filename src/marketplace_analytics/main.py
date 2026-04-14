from __future__ import annotations

from marketplace_analytics.config import get_config
from marketplace_analytics.pipelines.etl import MarketplaceETLPipeline


def main() -> None:
    pipeline = MarketplaceETLPipeline(get_config())
    artifacts = pipeline.run()
    print("Marketplace ETL completed.")
    print(f"Generated {len(artifacts.daily_kpis)} daily KPI rows and {len(artifacts.insights)} insights.")


if __name__ == "__main__":
    main()
