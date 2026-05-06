from warehouse_simulator import SimulationConfig, simulate_warehouse_workflow, summarize_simulation


def test_simulator_creates_rows_for_each_station() -> None:
    events = simulate_warehouse_workflow(SimulationConfig(packages=5, seed=7))
    assert len(events) == 30
    assert events["station"].nunique() == 6


def test_simulation_summary_sorts_by_bottleneck_score() -> None:
    events = simulate_warehouse_workflow(SimulationConfig(packages=80, seed=7, packing_capacity_per_min=20))
    summary = summarize_simulation(events)
    assert summary.iloc[0]["bottleneck_score"] >= summary.iloc[-1]["bottleneck_score"]
    assert "throughput_per_hour" in summary.columns
