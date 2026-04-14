import pandas as pd

from marketplace_analytics.analytics.metrics import MetricsBuilder


def test_daily_kpis_contains_conversion_rate() -> None:
    sessions = pd.DataFrame(
        {
            "session_id": ["s1", "s2"],
            "user_id": [1, 2],
            "session_start": pd.to_datetime(["2026-01-01", "2026-01-01"]),
            "session_duration_sec": [300, 500],
        }
    )
    orders = pd.DataFrame(
        {
            "order_id": ["o1"],
            "user_id": [1],
            "session_id": ["s1"],
            "order_ts": pd.to_datetime(["2026-01-01"]),
            "gross_revenue": [100.0],
            "net_revenue": [95.0],
        }
    )
    refunds = pd.DataFrame(columns=["order_id", "refund_ts", "refund_amount"])
    result = MetricsBuilder().build_daily_kpis(sessions, orders, refunds)
    assert round(result.loc[0, "conversion_rate"], 4) == 0.5


def test_funnel_stage_order_is_stable() -> None:
    events = pd.DataFrame(
        {
            "event_id": ["1", "2", "3"],
            "user_id": [10, 10, 10],
            "event_type": ["session_start", "add_to_cart", "purchase"],
        }
    )
    result = MetricsBuilder().build_funnel(events)
    assert result["stage"].tolist() == ["Session", "Add to Cart", "Purchase"]
