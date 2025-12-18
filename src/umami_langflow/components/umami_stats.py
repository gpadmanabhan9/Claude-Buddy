"""Umami Stats Component for Langflow."""

from langflow.io import BoolInput, Output
from langflow.schema import Data

from umami_langflow.components.base import UmamiBaseComponent


class UmamiStatsComponent(UmamiBaseComponent):
    """Fetch website statistics from Umami Analytics.

    This component retrieves key metrics including pageviews, visitors,
    visits, bounces, and total time spent on your website.
    """

    display_name = "Umami Stats"
    description = "Get website statistics (pageviews, visitors, bounces, etc.) from Umami Analytics"
    icon = "bar-chart-2"
    name = "UmamiStats"

    inputs = UmamiBaseComponent.inputs + [
        BoolInput(
            name="include_active",
            display_name="Include Active Visitors",
            info="Also fetch the current number of active visitors",
            value=True,
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="Stats Text", name="stats_text", method="get_stats_text"),
        Output(display_name="Stats Data", name="stats_data", method="get_stats_data"),
    ]

    def get_stats_text(self) -> str:
        """Get formatted statistics as text."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            stats = client.get_stats(self.website_id, start_at, end_at)
            report = client.format_stats_report(stats)

            if self.include_active:
                active = client.get_active_visitors(self.website_id)
                report += f"\nCurrently Active: {active} visitor(s)"

            return report
        finally:
            client.close()

    def get_stats_data(self) -> Data:
        """Get statistics as structured data."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            stats = client.get_stats(self.website_id, start_at, end_at)

            data = {
                "pageviews": stats.pageviews,
                "visitors": stats.visitors,
                "visits": stats.visits,
                "bounces": stats.bounces,
                "total_time": stats.total_time,
                "bounce_rate": (stats.bounces / stats.visits * 100) if stats.visits > 0 else 0,
                "avg_time_per_visit": stats.total_time / stats.visits if stats.visits > 0 else 0,
                "time_range": self.time_range,
            }

            if self.include_active:
                data["active_visitors"] = client.get_active_visitors(self.website_id)

            return Data(data=data)
        finally:
            client.close()
