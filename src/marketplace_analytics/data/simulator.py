from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from marketplace_analytics.config import SimulationConfig


CHANNELS = ["Organic", "Paid Search", "Social", "Affiliates", "Email", "Direct"]
DEVICE_TYPES = ["mobile", "desktop", "tablet"]
CATEGORIES = ["Electronics", "Home", "Beauty", "Fashion", "Sports", "Books", "Groceries"]
EVENT_TYPES = ["session_start", "page_view", "search", "product_view", "add_to_cart", "checkout_start", "purchase"]
REGIONS = ["North", "South", "West", "East", "Central"]


@dataclass(slots=True)
class MarketplaceDataBundle:
    users: pd.DataFrame
    sellers: pd.DataFrame
    products: pd.DataFrame
    sessions: pd.DataFrame
    events: pd.DataFrame
    orders: pd.DataFrame
    refunds: pd.DataFrame


class MarketplaceSimulator:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config
        self.rng = np.random.default_rng(config.seed)

    def build(self) -> MarketplaceDataBundle:
        users = self._simulate_users()
        sellers = self._simulate_sellers()
        products = self._simulate_products(sellers)
        sessions = self._simulate_sessions(users)
        events = self._simulate_events(sessions, products)
        orders = self._simulate_orders(events, products, sellers)
        refunds = self._simulate_refunds(orders)
        return MarketplaceDataBundle(users, sellers, products, sessions, events, orders, refunds)

    def _simulate_users(self) -> pd.DataFrame:
        signup_dates = self._random_dates(self.config.user_count, self.config.days + 90)
        return pd.DataFrame(
            {
                "user_id": np.arange(1, self.config.user_count + 1),
                "signup_date": signup_dates,
                "region": self.rng.choice(REGIONS, self.config.user_count),
                "device_preference": self.rng.choice(DEVICE_TYPES, self.config.user_count, p=[0.62, 0.31, 0.07]),
                "acquisition_channel": self.rng.choice(CHANNELS, self.config.user_count, p=[0.23, 0.22, 0.16, 0.08, 0.13, 0.18]),
                "is_premium": self.rng.choice([0, 1], self.config.user_count, p=[0.78, 0.22]),
            }
        )

    def _simulate_sellers(self) -> pd.DataFrame:
        ratings = np.clip(self.rng.normal(4.25, 0.4, self.config.seller_count), 2.7, 5.0)
        return pd.DataFrame(
            {
                "seller_id": np.arange(1, self.config.seller_count + 1),
                "seller_tier": self.rng.choice(["enterprise", "mid_market", "long_tail"], self.config.seller_count, p=[0.08, 0.27, 0.65]),
                "seller_region": self.rng.choice(REGIONS, self.config.seller_count),
                "seller_rating": np.round(ratings, 2),
                "seller_age_days": self.rng.integers(120, 2200, self.config.seller_count),
            }
        )

    def _simulate_products(self, sellers: pd.DataFrame) -> pd.DataFrame:
        seller_ids = self.rng.choice(sellers["seller_id"], self.config.product_count)
        base_prices = np.exp(self.rng.normal(3.9, 0.75, self.config.product_count))
        return pd.DataFrame(
            {
                "product_id": np.arange(1, self.config.product_count + 1),
                "seller_id": seller_ids,
                "category": self.rng.choice(CATEGORIES, self.config.product_count),
                "price": np.round(np.clip(base_prices, 8, 1200), 2),
                "margin_pct": np.round(np.clip(self.rng.normal(0.34, 0.10, self.config.product_count), 0.08, 0.72), 3),
                "inventory_units": self.rng.integers(10, 400, self.config.product_count),
                "is_featured": self.rng.choice([0, 1], self.config.product_count, p=[0.82, 0.18]),
            }
        )

    def _simulate_sessions(self, users: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict] = []
        end_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        for day_offset in range(self.config.days):
            date = end_date - timedelta(days=self.config.days - day_offset)
            daily_sessions = int(self.rng.integers(*self.config.daily_sessions_range))
            sample_users = self.rng.choice(users["user_id"], daily_sessions, replace=True)
            channels = self.rng.choice(CHANNELS, daily_sessions, p=[0.21, 0.25, 0.17, 0.09, 0.12, 0.16])
            devices = self.rng.choice(DEVICE_TYPES, daily_sessions, p=[0.64, 0.29, 0.07])
            for idx in range(daily_sessions):
                rows.append(
                    {
                        "session_id": f"S{day_offset:03d}{idx:05d}",
                        "user_id": int(sample_users[idx]),
                        "session_start": date + timedelta(minutes=int(self.rng.integers(0, 1439))),
                        "channel": channels[idx],
                        "device_type": devices[idx],
                        "session_duration_sec": int(np.clip(self.rng.normal(540, 260), 45, 3600)),
                    }
                )
        return pd.DataFrame(rows)

    def _simulate_events(self, sessions: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict] = []
        product_ids = products["product_id"].to_numpy()
        for session in sessions.itertuples(index=False):
            event_count = int(self.rng.integers(3, 11))
            ordered_event_types = ["session_start", "page_view", "search"]
            if self.rng.random() < 0.72:
                ordered_event_types.append("product_view")
            if self.rng.random() < 0.33:
                ordered_event_types.append("add_to_cart")
            if self.rng.random() < 0.19:
                ordered_event_types.append("checkout_start")
            if self.rng.random() < 0.12:
                ordered_event_types.append("purchase")
            while len(ordered_event_types) < event_count:
                ordered_event_types.insert(-1, self.rng.choice(EVENT_TYPES[1:-1]))
            ordered_event_types = ordered_event_types[:event_count]
            for seq, event_type in enumerate(ordered_event_types, start=1):
                rows.append(
                    {
                        "event_id": f"{session.session_id}-E{seq:02d}",
                        "session_id": session.session_id,
                        "user_id": session.user_id,
                        "event_ts": pd.Timestamp(session.session_start) + pd.to_timedelta(seq * int(self.rng.integers(8, 95)), unit="s"),
                        "event_type": event_type,
                        "product_id": int(self.rng.choice(product_ids)) if event_type in {"product_view", "add_to_cart", "purchase"} else np.nan,
                        "search_results_count": int(self.rng.integers(8, 140)) if event_type == "search" else np.nan,
                    }
                )
        return pd.DataFrame(rows)

    def _simulate_orders(self, events: pd.DataFrame, products: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
        purchase_events = events[events["event_type"] == "purchase"].copy()
        priced_products = products.set_index("product_id")
        seller_lookup = sellers.set_index("seller_id")
        rows: list[dict] = []
        for purchase in purchase_events.itertuples(index=False):
            if pd.isna(purchase.product_id):
                continue
            product = priced_products.loc[int(purchase.product_id)]
            seller = seller_lookup.loc[int(product["seller_id"])]
            quantity = int(self.rng.integers(1, 4))
            gross = float(product["price"]) * quantity
            discount = gross * float(np.clip(self.rng.normal(0.08, 0.06), 0, 0.25))
            shipping = float(np.clip(self.rng.normal(8.5, 2.8), 2.5, 19.0))
            rows.append(
                {
                    "order_id": f"O-{purchase.session_id}",
                    "user_id": purchase.user_id,
                    "session_id": purchase.session_id,
                    "product_id": int(purchase.product_id),
                    "seller_id": int(product["seller_id"]),
                    "order_ts": purchase.event_ts,
                    "quantity": quantity,
                    "gross_revenue": round(gross, 2),
                    "discount_amount": round(discount, 2),
                    "shipping_fee": round(shipping, 2),
                    "net_revenue": round(gross - discount + shipping, 2),
                    "seller_tier": seller["seller_tier"],
                    "fulfillment_days": int(np.clip(self.rng.normal(3.6, 1.8), 1, 10)),
                }
            )
        orders = pd.DataFrame(rows)
        if not orders.empty:
            anomaly_idx = orders.sample(min(12, len(orders)), random_state=self.config.seed).index
            orders.loc[anomaly_idx, "discount_amount"] = orders.loc[anomaly_idx, "gross_revenue"] * 1.05
        return orders

    def _simulate_refunds(self, orders: pd.DataFrame) -> pd.DataFrame:
        if orders.empty:
            return pd.DataFrame(columns=["refund_id", "order_id", "refund_ts", "refund_amount", "refund_reason"])
        mask = self.rng.random(len(orders)) < self.config.refund_rate
        refunded_orders = orders.loc[mask]
        reasons = ["damaged", "late_delivery", "quality_issue", "wrong_item", "buyer_remorse"]
        return pd.DataFrame(
            {
                "refund_id": [f"R-{order_id}" for order_id in refunded_orders["order_id"]],
                "order_id": refunded_orders["order_id"].to_list(),
                "refund_ts": pd.to_datetime(refunded_orders["order_ts"]) + pd.to_timedelta(self.rng.integers(1, 21, len(refunded_orders)), unit="D"),
                "refund_amount": np.round(refunded_orders["net_revenue"].to_numpy() * self.rng.uniform(0.5, 1.0, len(refunded_orders)), 2),
                "refund_reason": self.rng.choice(reasons, len(refunded_orders)),
            }
        )

    def _random_dates(self, count: int, days_back: int) -> pd.Series:
        anchor = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        offsets = self.rng.integers(0, days_back, count)
        return pd.to_datetime([anchor - timedelta(days=int(offset)) for offset in offsets])
