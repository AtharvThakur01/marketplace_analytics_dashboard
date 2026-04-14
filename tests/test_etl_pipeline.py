import pandas as pd

from etl_pipeline import clean_marketplace_data


def test_clean_marketplace_data_fills_and_clips_values() -> None:
    raw = pd.DataFrame(
        {
            "event_id": ["1"],
            "event_date": ["2026-01-01"],
            "user_id": [1001],
            "seller_id": [201],
            "product_id": [10001],
            "session_id": ["s1"],
            "channel": [None],
            "device_type": ["mobile"],
            "category": ["Electronics"],
            "event_type": ["purchase"],
            "unit_price": [-10.0],
            "quantity": [1],
            "revenue": [50.0],
            "is_refund": [1],
        }
    )
    result = clean_marketplace_data(raw)
    assert result.loc[0, "channel"] == "Unknown"
    assert result.loc[0, "unit_price"] == 0
    assert result.loc[0, "is_purchase"] == 1
    assert result.loc[0, "net_revenue"] == 25.0
