"""Base component for Umami Langflow components."""

from datetime import datetime, timedelta
from typing import Any

from langflow.custom import Component
from langflow.io import DropdownInput, IntInput, SecretStrInput, StrInput

from umami_langflow.client import UmamiClient


class UmamiBaseComponent(Component):
    """Base component with common Umami configuration inputs."""

    display_name = "Umami Base"
    description = "Base component for Umami Analytics integration"
    icon = "chart-bar"

    inputs = [
        SecretStrInput(
            name="api_token",
            display_name="API Token",
            info="Your Umami API token for authentication",
            required=True,
        ),
        StrInput(
            name="base_url",
            display_name="Umami URL",
            info="Base URL of your Umami instance (e.g., https://analytics.example.com)",
            required=True,
        ),
        StrInput(
            name="website_id",
            display_name="Website ID",
            info="The ID of the website to query",
            required=True,
        ),
        DropdownInput(
            name="time_range",
            display_name="Time Range",
            options=["24h", "7d", "30d", "90d", "365d", "custom"],
            value="7d",
            info="Time range for analytics data",
        ),
        IntInput(
            name="custom_days",
            display_name="Custom Days",
            info="Number of days for custom time range (only used if Time Range is 'custom')",
            value=30,
            advanced=True,
        ),
    ]

    def get_client(self) -> UmamiClient:
        """Create and return an Umami client instance."""
        return UmamiClient(
            base_url=self.base_url,
            api_token=self.api_token,
        )

    def get_time_range(self) -> tuple[datetime, datetime]:
        """Get start and end datetime based on selected time range."""
        end_at = datetime.now()

        time_ranges = {
            "24h": 1,
            "7d": 7,
            "30d": 30,
            "90d": 90,
            "365d": 365,
        }

        if self.time_range == "custom":
            days = self.custom_days or 30
        else:
            days = time_ranges.get(self.time_range, 7)

        start_at = end_at - timedelta(days=days)
        return start_at, end_at

    def format_output(self, data: Any) -> str:
        """Format data for output. Override in subclasses."""
        return str(data)
