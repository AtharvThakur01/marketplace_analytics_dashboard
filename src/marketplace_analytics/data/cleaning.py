from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


REQUIRED_COLUMNS = {
    "users": {"user_id", "signup_date", "region", "device_preference", "acquisition_channel", "is_premium"},
    "sellers": {"seller_id", "seller_tier", "seller_region", "seller_rating", "seller_age_days"},
    "products": {"product_id", "seller_id", "category", "price", "margin_pct", "inventory_units", "is_featured"},
    "sessions": {"session_id", "user_id", "session_start", "channel", "device_type", "session_duration_sec"},
    "events": {"event_id", "session_id", "user_id", "event_ts", "event_type"},
    "orders": {"order_id", "user_id", "session_id", "product_id", "seller_id", "order_ts", "gross_revenue", "discount_amount", "net_revenue"},
    "refunds": {"refund_id", "order_id", "refund_ts", "refund_amount", "refund_reason"},
}


@dataclass(slots=True)
class CleanedBundle:
    users: pd.DataFrame
    sellers: pd.DataFrame
    products: pd.DataFrame
    sessions: pd.DataFrame
    events: pd.DataFrame
    orders: pd.DataFrame
    refunds: pd.DataFrame
    quality_report: pd.DataFrame


class DataCleaner:
    def validate_columns(self, frame_name: str, df: pd.DataFrame) -> None:
        missing = REQUIRED_COLUMNS[frame_name] - set(df.columns)
        if missing:
            raise ValueError(f"{frame_name} missing required columns: {sorted(missing)}")

    def clean(self, raw_bundle) -> CleanedBundle:
        quality_issues: list[dict] = []
        cleaned = {}
        for frame_name in REQUIRED_COLUMNS:
            frame = getattr(raw_bundle, frame_name).copy()
            self.validate_columns(frame_name, frame)
            cleaned[frame_name], issues = getattr(self, f"_clean_{frame_name}")(frame)
            quality_issues.extend(issues)
        return CleanedBundle(**cleaned, quality_report=pd.DataFrame(quality_issues))

    def _clean_users(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        df["signup_date"] = pd.to_datetime(df["signup_date"])
        return df.drop_duplicates(subset=["user_id"]), [{"dataset": "users", "issue": "duplicates_removed", "count": 0}]

    def _clean_sellers(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        df["seller_rating"] = df["seller_rating"].clip(1.0, 5.0)
        return df.drop_duplicates(subset=["seller_id"]), [{"dataset": "sellers", "issue": "duplicates_removed", "count": 0}]

    def _clean_products(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        invalid = int((df["price"] <= 0).sum())
        return df[df["price"] > 0].drop_duplicates(subset=["product_id"]), [{"dataset": "products", "issue": "non_positive_prices_removed", "count": invalid}]

    def _clean_sessions(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        df["session_start"] = pd.to_datetime(df["session_start"])
        overlong = int((df["session_duration_sec"] > 3600).sum())
        df["session_duration_sec"] = df["session_duration_sec"].clip(30, 3600)
        return df.drop_duplicates(subset=["session_id"]), [{"dataset": "sessions", "issue": "durations_clipped", "count": overlong}]

    def _clean_events(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        df["event_ts"] = pd.to_datetime(df["event_ts"])
        missing_product_context = int(df["product_id"].isna().sum())
        df = df.sort_values(["session_id", "event_ts"]).drop_duplicates(subset=["event_id"])
        return df, [{"dataset": "events", "issue": "events_without_product_context", "count": missing_product_context}]

    def _clean_orders(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        df["order_ts"] = pd.to_datetime(df["order_ts"])
        anomalous_discounts = int((df["discount_amount"] > df["gross_revenue"]).sum())
        df["discount_amount"] = df[["discount_amount", "gross_revenue"]].min(axis=1)
        df["net_revenue"] = (df["gross_revenue"] - df["discount_amount"] + df["shipping_fee"]).round(2)
        return df.drop_duplicates(subset=["order_id"]), [{"dataset": "orders", "issue": "discounts_capped_to_gross", "count": anomalous_discounts}]

    def _clean_refunds(self, df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
        if df.empty:
            return df, [{"dataset": "refunds", "issue": "empty_refund_set", "count": 0}]
        df["refund_ts"] = pd.to_datetime(df["refund_ts"])
        negative = int((df["refund_amount"] < 0).sum())
        df["refund_amount"] = df["refund_amount"].clip(lower=0)
        return df.drop_duplicates(subset=["refund_id"]), [{"dataset": "refunds", "issue": "negative_refunds_clipped", "count": negative}]
