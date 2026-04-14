from __future__ import annotations

import pandas as pd


class InsightGenerator:
    def generate(self, daily_kpis: pd.DataFrame, channel_performance: pd.DataFrame, seller_performance: pd.DataFrame) -> list[str]:
        insights: list[str] = []
        latest = daily_kpis.sort_values("date").tail(30)
        if not latest.empty:
            revenue_growth = (latest["net_revenue"].iloc[-1] / max(latest["net_revenue"].iloc[0], 1)) - 1
            conversion_delta = latest["conversion_rate"].iloc[-7:].mean() - latest["conversion_rate"].iloc[:7].mean()
            insights.append(
                f"Net revenue moved {revenue_growth:.1%} across the last 30 active days, while conversion shifted by {conversion_delta:.2%} between the first and last week of that period."
            )
        if not channel_performance.empty:
            top_channel = channel_performance.iloc[0]
            low_channel = channel_performance.sort_values("conversion_rate").iloc[0]
            insights.append(
                f"{top_channel['channel']} is the leading demand source with {top_channel['share_of_revenue']:.1%} of marketplace revenue; {low_channel['channel']} has the weakest conversion and is the clearest acquisition optimization target."
            )
        if not seller_performance.empty:
            high_risk = seller_performance.sort_values(["refund_rate", "orders"], ascending=[False, False]).iloc[0]
            top_seller = seller_performance.iloc[0]
            insights.append(
                f"Seller {int(top_seller['seller_id'])} leads monetization, but seller {int(high_risk['seller_id'])} shows the highest refund pressure, suggesting a quality or fulfillment review."
            )
        return insights
