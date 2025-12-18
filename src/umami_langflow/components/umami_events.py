"""Umami Events Component for Langflow."""

from langflow.io import IntInput, Output
from langflow.schema import Data

from umami_langflow.components.base import UmamiBaseComponent


class UmamiEventsComponent(UmamiBaseComponent):
    """Fetch custom events from Umami Analytics.

    This component retrieves custom event data tracked on your website,
    including event names and their occurrence counts.
    """

    display_name = "Umami Events"
    description = "Get custom events from Umami Analytics"
    icon = "zap"
    name = "UmamiEvents"

    inputs = UmamiBaseComponent.inputs + [
        IntInput(
            name="limit",
            display_name="Limit",
            info="Maximum number of events to return",
            value=10,
        ),
    ]

    outputs = [
        Output(display_name="Events Text", name="events_text", method="get_events_text"),
        Output(display_name="Events Data", name="events_data", method="get_events_data"),
    ]

    def get_events_text(self) -> str:
        """Get formatted events as text."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            events = client.get_events(self.website_id, start_at, end_at, self.limit)

            if not events:
                return f"No events found for the selected time range ({self.time_range})"

            lines = [f"Custom Events ({self.time_range})", "=" * 40]
            for event in events:
                lines.append(f"  {event.x}: {event.y:,} occurrences")

            total = sum(e.y for e in events)
            lines.append(f"\nTotal Events: {total:,}")

            return "\n".join(lines)
        finally:
            client.close()

    def get_events_data(self) -> Data:
        """Get events as structured data."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            events = client.get_events(self.website_id, start_at, end_at, self.limit)

            return Data(
                data={
                    "time_range": self.time_range,
                    "events": [{"name": e.x, "count": e.y} for e in events],
                    "total_events": sum(e.y for e in events),
                }
            )
        finally:
            client.close()
