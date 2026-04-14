# Marketplace Analytics Dashboard

Marketplace Analytics Dashboard is a production-minded MVP for simulating marketplace activity, cleaning and transforming the data, analyzing user behavior, and exploring the results in a Streamlit dashboard.

## Project Structure

```text
marketplace_analytics_dashboard/
├── Dockerfile
├── README.md
├── requirements.txt
├── data/
│   ├── processed/
│   ├── raw/
│   ├── warehouse/
│   └── sample_marketplace_orders.csv
├── src/
│   ├── analysis.py
│   ├── dashboard.py
│   ├── data_generation.py
│   ├── etl_pipeline.py
│   └── utils.py
└── tests/
```

## Features

- Synthetic marketplace data generation with realistic marketplace entities
- ETL pipeline with validation, cleaning, enrichment, and KPI output
- User behavior analysis including funnel, channel, and retention-style views
- Streamlit dashboard for business monitoring
- Logging, modular functions, and CLI execution

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/etl_pipeline.py --rows 5000
streamlit run src/dashboard.py
pytest
```

## CLI Usage

Generate datasets and run the full ETL:

```bash
python src/etl_pipeline.py --rows 5000 --seed 42
```

Optional flags:

- `--rows`: number of marketplace events to simulate
- `--seed`: random seed for reproducible data
- `--raw-path`: optional output path for raw data
- `--processed-path`: optional output path for cleaned data
- `--warehouse-path`: optional output path for analytics-ready outputs

## Outputs

- `data/raw/marketplace_events.csv`: simulated raw dataset
- `data/processed/marketplace_events_clean.csv`: cleaned and enriched event-level data
- `data/warehouse/daily_metrics.csv`: daily KPI summary
- `data/warehouse/channel_metrics.csv`: acquisition and conversion metrics by channel
- `data/warehouse/funnel_metrics.csv`: funnel stage counts and conversion
- `data/warehouse/insights.txt`: narrative insights generated from the data

## Docker

Build and run the dashboard:

```bash
docker build -t marketplace-dashboard .
docker run -p 8501:8501 marketplace-dashboard
```

Then open `http://localhost:8501`.

## Testing

```bash
pytest
```

## Notes

- The included sample dataset is intentionally small for quick inspection.
- The ETL pipeline can generate larger data volumes for dashboard demos.
- Logging is enabled across the generator, ETL pipeline, and analysis modules to support debugging and observability.
