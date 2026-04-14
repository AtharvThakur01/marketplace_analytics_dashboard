from __future__ import annotations

import pandas as pd


class MetricsBuilder:
    def build_daily_kpis(self, sessions: pd.DataFrame, orders: pd.DataFrame, refunds: pd.DataFrame) -> pd.DataFrame:
        session_daily = (
            sessions.assign(date=pd.to_datetime(sessions["session_start"]).dt.date)
            .groupby("date", as_index=False)
            .agg(sessions=("session_id", "nunique"), active_users=("user_id", "nunique"), avg_session_duration_sec=("session_duration_sec", "mean"))
        )
        order_daily = (
            orders.assign(date=pd.to_datetime(orders["order_ts"]).dt.date)
            .groupby("date", as_index=False)
            .agg(
                orders=("order_id", "nunique"),
                buyers=("user_id", "nunique"),
                gross_revenue=("gross_revenue", "sum"),
                net_revenue=("net_revenue", "sum"),
                average_order_value=("net_revenue", "mean"),
            )
        )
        refund_daily = (
            refunds.assign(date=pd.to_datetime(refunds["refund_ts"]).dt.date)
            .groupby("date", as_index=False)
            .agg(refund_amount=("refund_amount", "sum"), refunded_orders=("order_id", "nunique"))
        )
        daily = session_daily.merge(order_daily, on="date", how="left").merge(refund_daily, on="date", how="left")
        daily = daily.infer_objects(copy=False).fillna(0)
        daily["conversion_rate"] = daily["orders"] / daily["sessions"]
        daily["refund_rate"] = daily["refunded_orders"] / daily["orders"].replace(0, pd.NA)
        daily["revenue_per_session"] = daily["net_revenue"] / daily["sessions"]
        return daily.fillna(0).sort_values("date")

    def build_channel_performance(self, sessions: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
        session_channel = sessions.groupby("channel", as_index=False).agg(sessions=("session_id", "nunique"), active_users=("user_id", "nunique"))
        orders_with_channel = orders.merge(sessions[["session_id", "channel"]], on="session_id", how="left")
        order_channel = orders_with_channel.groupby("channel", as_index=False).agg(
            orders=("order_id", "nunique"),
            net_revenue=("net_revenue", "sum"),
            average_order_value=("net_revenue", "mean"),
        )
        channel = session_channel.merge(order_channel, on="channel", how="left").fillna(0)
        channel["conversion_rate"] = channel["orders"] / channel["sessions"]
        channel["share_of_revenue"] = channel["net_revenue"] / channel["net_revenue"].sum()
        return channel.sort_values("net_revenue", ascending=False)

    def build_seller_performance(self, sellers: pd.DataFrame, orders: pd.DataFrame, refunds: pd.DataFrame) -> pd.DataFrame:
        seller_orders = orders.groupby("seller_id", as_index=False).agg(
            orders=("order_id", "nunique"),
            units=("quantity", "sum"),
            net_revenue=("net_revenue", "sum"),
            avg_fulfillment_days=("fulfillment_days", "mean"),
        )
        seller_refunds = (
            refunds.merge(orders[["order_id", "seller_id"]], on="order_id", how="left")
            .groupby("seller_id", as_index=False)
            .agg(refund_amount=("refund_amount", "sum"), refunded_orders=("order_id", "nunique"))
        )
        seller_perf = sellers.merge(seller_orders, on="seller_id", how="left").merge(seller_refunds, on="seller_id", how="left").fillna(0)
        seller_perf["refund_rate"] = seller_perf["refunded_orders"] / seller_perf["orders"].replace(0, pd.NA)
        seller_perf["net_revenue_per_order"] = seller_perf["net_revenue"] / seller_perf["orders"].replace(0, pd.NA)
        return seller_perf.fillna(0).sort_values("net_revenue", ascending=False)

    def build_user_cohorts(self, users: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
        users = users.copy()
        users["cohort_month"] = pd.to_datetime(users["signup_date"]).dt.to_period("M").dt.to_timestamp()
        orders = orders.merge(users[["user_id", "cohort_month"]], on="user_id", how="left")
        orders["order_month"] = pd.to_datetime(orders["order_ts"]).dt.to_period("M").dt.to_timestamp()
        orders["cohort_index"] = (
            (orders["order_month"].dt.year - orders["cohort_month"].dt.year) * 12
            + (orders["order_month"].dt.month - orders["cohort_month"].dt.month)
        )
        return orders.groupby(["cohort_month", "cohort_index"], as_index=False).agg(
            users=("user_id", "nunique"),
            net_revenue=("net_revenue", "sum"),
            orders=("order_id", "nunique"),
        )

    def build_funnel(self, events: pd.DataFrame) -> pd.DataFrame:
        stage_map = {
            "session_start": "Session",
            "product_view": "Product View",
            "add_to_cart": "Add to Cart",
            "checkout_start": "Checkout",
            "purchase": "Purchase",
        }
        funnel = (
            events[events["event_type"].isin(stage_map)]
            .assign(stage=lambda df: df["event_type"].map(stage_map))
            .groupby("stage", as_index=False)
            .agg(users=("user_id", "nunique"), events=("event_id", "count"))
        )
        order = ["Session", "Product View", "Add to Cart", "Checkout", "Purchase"]
        funnel["stage"] = pd.Categorical(funnel["stage"], categories=order, ordered=True)
        funnel = funnel.sort_values("stage")
        funnel["stage_conversion"] = funnel["users"] / funnel["users"].max()
        return funnel
