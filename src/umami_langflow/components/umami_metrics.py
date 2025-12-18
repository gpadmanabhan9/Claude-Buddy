"""Umami Metrics Component for Langflow."""

from langflow.io import DropdownInput, IntInput, Output
from langflow.schema import Data

from umami_langflow.client import UmamiClient
from umami_langflow.client.umami_client import MetricType
from umami_langflow.components.base import UmamiBaseComponent


class UmamiMetricsComponent(UmamiBaseComponent):
    """Fetch metrics from Umami Analytics.

    This component retrieves various metrics including browsers, operating systems,
    devices, countries, referrers, and more.
    """

    display_name = "Umami Metrics"
    description = "Get metrics (browsers, OS, devices, countries, referrers) from Umami Analytics"
    icon = "pie-chart"
    name = "UmamiMetrics"

    inputs = UmamiBaseComponent.inputs + [
        DropdownInput(
            name="metric_type",
            display_name="Metric Type",
            options=[
                "browser",
                "os",
                "device",
                "country",
                "region",
                "city",
                "language",
                "referrer",
                "screen",
                "query",
            ],
            value="browser",
            info="Type of metric to retrieve",
        ),
        IntInput(
            name="limit",
            display_name="Limit",
            info="Maximum number of results to return",
            value=10,
        ),
    ]

    outputs = [
        Output(display_name="Metrics Text", name="metrics_text", method="get_metrics_text"),
        Output(display_name="Metrics Data", name="metrics_data", method="get_metrics_data"),
    ]

    def _get_metric_type(self) -> MetricType:
        """Convert string metric type to MetricType enum."""
        metric_map = {
            "browser": MetricType.BROWSER,
            "os": MetricType.OS,
            "device": MetricType.DEVICE,
            "country": MetricType.COUNTRY,
            "region": MetricType.REGION,
            "city": MetricType.CITY,
            "language": MetricType.LANGUAGE,
            "referrer": MetricType.REFERRER,
            "screen": MetricType.SCREEN,
            "query": MetricType.QUERY,
        }
        return metric_map.get(self.metric_type, MetricType.BROWSER)

    def get_metrics_text(self) -> str:
        """Get formatted metrics as text."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            metrics = client.get_metrics(
                self.website_id,
                self._get_metric_type(),
                start_at,
                end_at,
                self.limit,
            )

            title = f"{self.metric_type.title()} Metrics ({self.time_range})"
            return client.format_metrics_report(metrics, title)
        finally:
            client.close()

    def get_metrics_data(self) -> Data:
        """Get metrics as structured data."""
        client = self.get_client()
        start_at, end_at = self.get_time_range()

        try:
            metrics = client.get_metrics(
                self.website_id,
                self._get_metric_type(),
                start_at,
                end_at,
                self.limit,
            )

            return Data(
                data={
                    "metric_type": self.metric_type,
                    "time_range": self.time_range,
                    "metrics": [{"label": m.x, "value": m.y} for m in metrics],
                    "total": sum(m.y for m in metrics),
                }
            )
        finally:
            client.close()
