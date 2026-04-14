import pandas as pd

from analysis import build_channel_metrics, build_daily_metrics, build_funnel_metrics


def test_daily_metrics_has_conversion_rate() -> None:
    df = pd.DataFrame(
        {
            "event_id": ["1", "2"],
            "event_date": pd.to_datetime(["2026-01-01", "2026-01-01"]),
            "user_id": [1, 2],
            "session_id": ["s1", "s2"],
            "channel": ["Organic", "Email"],
            "event_type": ["purchase", "view"],
            "is_purchase": [1, 0],
            "refund_amount": [0.0, 0.0],
            "net_revenue": [100.0, 0.0],
        }
    )
    result = build_daily_metrics(df)
    assert round(result.loc[0, "conversion_rate"], 4) == 0.5


def test_funnel_metrics_stage_order_is_correct() -> None:
    df = pd.DataFrame(
        {
            "user_id": [1, 1, 1, 1],
            "event_type": ["view", "add_to_cart", "checkout", "purchase"],
        }
    )
    result = build_funnel_metrics(df)
    assert result["stage"].astype(str).tolist() == ["view", "add_to_cart", "checkout", "purchase"]


def test_channel_metrics_sorts_by_revenue() -> None:
    df = pd.DataFrame(
        {
            "channel": ["Organic", "Email"],
            "user_id": [1, 2],
            "session_id": ["s1", "s2"],
            "is_purchase": [1, 1],
            "net_revenue": [200.0, 50.0],
        }
    )
    result = build_channel_metrics(df)
    assert result.iloc[0]["channel"] == "Organic"
