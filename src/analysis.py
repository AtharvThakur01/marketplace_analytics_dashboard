from __future__ import annotations

import pandas as pd

from utils import safe_divide


def build_daily_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Create daily KPI metrics for dashboard and reporting use."""
    daily = (
        df.groupby("event_date", as_index=False)
        .agg(
            events=("event_id", "count"),
            users=("user_id", "nunique"),
            sessions=("session_id", "nunique"),
            purchases=("is_purchase", "sum"),
            revenue=("net_revenue", "sum"),
            refunds=("refund_amount", "sum"),
        )
        .sort_values("event_date")
    )
    daily["conversion_rate"] = safe_divide(daily["purchases"], daily["sessions"])
    daily["refund_rate"] = safe_divide(daily["refunds"], daily["revenue"])
    daily["avg_revenue_per_user"] = safe_divide(daily["revenue"], daily["users"])
    return daily


def build_channel_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate acquisition and revenue performance by channel."""
    channel = (
        df.groupby("channel", as_index=False)
        .agg(
            users=("user_id", "nunique"),
            sessions=("session_id", "nunique"),
            purchases=("is_purchase", "sum"),
            revenue=("net_revenue", "sum"),
        )
        .sort_values("revenue", ascending=False)
    )
    channel["conversion_rate"] = safe_divide(channel["purchases"], channel["sessions"])
    channel["revenue_share"] = safe_divide(channel["revenue"], pd.Series([channel["revenue"].sum()] * len(channel)))
    return channel


def build_funnel_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Build a simple user funnel from event types."""
    stage_order = ["view", "add_to_cart", "checkout", "purchase"]
    funnel = (
        df.groupby("event_type", as_index=False)
        .agg(users=("user_id", "nunique"))
        .rename(columns={"event_type": "stage"})
    )
    funnel["stage"] = pd.Categorical(funnel["stage"], categories=stage_order, ordered=True)
    funnel = funnel.sort_values("stage")
    funnel["conversion_from_start"] = safe_divide(funnel["users"], pd.Series([funnel["users"].max()] * len(funnel)))
    return funnel


def generate_insights(daily: pd.DataFrame, channel: pd.DataFrame, funnel: pd.DataFrame) -> list[str]:
    """Produce concise text insights for business stakeholders."""
    insights: list[str] = []

    if not daily.empty:
        latest = daily.iloc[-1]
        insights.append(
            f"Latest day revenue was ${latest['revenue']:,.0f} across {int(latest['sessions'])} sessions with {latest['conversion_rate']:.2%} conversion."
        )

    if not channel.empty:
        top_channel = channel.iloc[0]
        insights.append(
            f"{top_channel['channel']} is the top revenue channel, contributing {top_channel['revenue_share']:.1%} of total revenue."
        )

    if not funnel.empty and len(funnel) > 1:
        final_stage = funnel.iloc[-1]
        insights.append(
            f"Only {final_stage['conversion_from_start']:.1%} of users reached purchase, which highlights checkout and cart-drop optimization potential."
        )

    return insights
