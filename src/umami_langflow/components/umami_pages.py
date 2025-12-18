"""Umami Top Pages Component for Langflow."""

from langflow.io import IntInput, Output
from langflow.schema import Data

from umami_langflow.components.base import UmamiBaseComponent


class UmamiTopPagesComponent(UmamiBaseComponent):
    """Fetch top pages from Umami Analytics.

    This component retrieves the most visited pages on your website
    along with their pageview counts.
    """

    display_name = "Umami Top Pages"
    description = "Get top pages by pageviews from Umami Analytics"
    icon = "file-text"
    name = "UmamiTopPages"

    inputs = UmamiBaseComponent.inputs + [
        IntInput(
            name="limit",
            display_name="Limit",
            info="Maximum number of pages to return",
            value=10,
        ),
    ]

    outputs = [
        Output(display_name="Pages Text", name="pages_text", method="get_pages_text"),
        Output(display_name="Pages Data", name="pages_data", method="get_pages_data"),
    ]

    def get_pages_text(self) -> str:
        """Get formatted top pages as text."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            pages = client.get_top_pages(self.website_id, start_at, end_at, self.limit)

            lines = [f"Top {len(pages)} Pages ({self.time_range})", "=" * 40]
            for i, page in enumerate(pages, 1):
                lines.append(f"{i}. {page.x}: {page.y:,} views")

            return "\n".join(lines)
        finally:
            client.close()

    def get_pages_data(self) -> Data:
        """Get top pages as structured data."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            pages = client.get_top_pages(self.website_id, start_at, end_at, self.limit)

            return Data(
                data={
                    "time_range": self.time_range,
                    "pages": [{"url": p.x, "views": p.y} for p in pages],
                    "total_views": sum(p.y for p in pages),
                }
            )
        finally:
            client.close()
