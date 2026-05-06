# Industry 4.0 Maintenance and Warehouse Optimization Dashboard

This project is a HelloFresh-style portfolio build for a working student maintenance role. It combines two practical operations projects:

1. Industry 4.0 Smart Monitoring Dashboard
2. Warehouse Workflow Optimization Simulator

The app uses synthetic automated-conveyor data to monitor equipment status, track maintenance KPIs, surface alerts, visualize workflow bottlenecks, and simulate package routing through warehouse stations.

## JD Fit

- Real-time-style operational monitoring for conveyors, scanners, sorters, labelers, and lift gates
- KPI tracking for availability, downtime, response time, throughput, alert rate, and critical incidents
- Automated alert log for maintenance response and escalation planning
- Workflow visualizations for CIP, 5S, workshop planning, and process optimization discussions
- Conveyor-based simulation to identify bottlenecks in scanner, sorter, packing, and dispatch steps
- CSV reporting outputs that can be opened in Excel or used in Python analysis

## Project Structure

```text
marketplace_analytics_dashboard/
├── Dockerfile
├── README.md
├── requirements.txt
├── data/
│   ├── processed/
│   ├── raw/
│   └── warehouse/
├── src/
│   ├── analysis.py
│   ├── dashboard.py
│   ├── data_generation.py
│   ├── etl_pipeline.py
│   ├── warehouse_simulator.py
│   └── utils.py
└── tests/
```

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

Generate synthetic monitoring data, clean it, create warehouse outputs, and run the simulator:

```bash
python src/etl_pipeline.py --rows 5000 --seed 42
```

Optional flags:

- `--rows`: number of maintenance monitoring events to simulate
- `--seed`: random seed for reproducible data
- `--raw-path`: optional output path for raw data
- `--processed-path`: optional output path for cleaned data
- `--warehouse-path`: optional output directory for reporting outputs

## Outputs

- `data/raw/maintenance_events.csv`: simulated raw Industry 4.0 equipment events
- `data/processed/maintenance_events_clean.csv`: cleaned and enriched event-level data
- `data/warehouse/daily_metrics.csv`: daily KPI summary
- `data/warehouse/equipment_metrics.csv`: equipment-level reliability and response metrics
- `data/warehouse/workflow_metrics.csv`: workflow bottleneck and throughput metrics
- `data/warehouse/alert_log.csv`: latest actionable alerts
- `data/warehouse/workflow_simulation.csv`: package-level conveyor simulation events
- `data/warehouse/workflow_simulation_summary.csv`: station-level simulator summary
- `data/warehouse/insights.txt`: short operational insights for maintenance and CIP discussions

## Resume Bullets

- Developed an Industry 4.0 smart monitoring dashboard for automated conveyor operations, including equipment status tracking, maintenance KPIs, and automated alert reporting.
- Built a warehouse workflow optimization simulator in Python to analyze scanner, sorter, packing, and dispatch bottlenecks under different capacity scenarios.
- Created Excel/Python-ready reporting views for downtime, availability, response time, throughput, alert rates, and continuous improvement planning.

## Docker

```bash
docker build -t maintenance-dashboard .
docker run -p 8501:8501 maintenance-dashboard
```

Then open `http://localhost:8501`.

## Testing

```bash
pytest
```
