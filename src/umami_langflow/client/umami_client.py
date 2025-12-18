"""Umami Analytics API Client.

A Python client for interacting with Umami Analytics API.
Supports both self-hosted and Umami Cloud instances.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Any

import httpx

from umami_langflow.client.models import (
    UmamiActiveVisitors,
    UmamiAuthResponse,
    UmamiEvent,
    UmamiMetric,
    UmamiPageview,
    UmamiPageviewsResponse,
    UmamiStats,
    UmamiWebsite,
)


class MetricType(str, Enum):
    """Types of metrics available in Umami."""

    URL = "url"
    REFERRER = "referrer"
    BROWSER = "browser"
    OS = "os"
    DEVICE = "device"
    COUNTRY = "country"
    REGION = "region"
    CITY = "city"
    LANGUAGE = "language"
    SCREEN = "screen"
    EVENT = "event"
    QUERY = "query"
    TITLE = "title"


class TimeUnit(str, Enum):
    """Time units for data aggregation."""

    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class UmamiClientError(Exception):
    """Base exception for Umami client errors."""

    pass


class UmamiAuthError(UmamiClientError):
    """Authentication error."""

    pass


class UmamiAPIError(UmamiClientError):
    """API request error."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class UmamiClient:
    """Client for interacting with Umami Analytics API.

    Example:
        ```python
        # Using API token (recommended)
        client = UmamiClient(
            base_url="https://analytics.example.com",
            api_token="your-api-token"
        )

        # Or authenticate with username/password
        client = UmamiClient(base_url="https://analytics.example.com")
        client.authenticate("admin", "password")

        # Get website stats
        stats = client.get_stats("website-id")
        print(f"Pageviews: {stats.pageviews}")
        ```
    """

    def __init__(
        self,
        base_url: str,
        api_token: str | None = None,
        timeout: float = 30.0,
    ):
        """Initialize the Umami client.

        Args:
            base_url: The base URL of your Umami instance (e.g., https://analytics.example.com)
            api_token: Optional API token for authentication (recommended over username/password)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)

    def _get_headers(self) -> dict[str, str]:
        """Get request headers including authorization if available."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return headers

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> Any:
        """Make an HTTP request to the Umami API.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            params: Query parameters
            json_data: JSON body data

        Returns:
            Parsed JSON response

        Raises:
            UmamiAuthError: If authentication fails
            UmamiAPIError: If the API request fails
        """
        url = f"{self.base_url}/api{endpoint}"

        try:
            response = self._client.request(
                method=method,
                url=url,
                headers=self._get_headers(),
                params=params,
                json=json_data,
            )

            if response.status_code == 401:
                raise UmamiAuthError("Authentication failed. Check your API token or credentials.")

            if response.status_code == 403:
                raise UmamiAuthError("Access forbidden. Insufficient permissions.")

            if response.status_code >= 400:
                raise UmamiAPIError(
                    f"API request failed: {response.text}",
                    status_code=response.status_code,
                )

            if response.status_code == 204:
                return None

            return response.json()

        except httpx.RequestError as e:
            raise UmamiAPIError(f"Request failed: {str(e)}")

    def authenticate(self, username: str, password: str) -> UmamiAuthResponse:
        """Authenticate with username and password.

        Args:
            username: Umami username
            password: Umami password

        Returns:
            Authentication response with token

        Note:
            Using an API token is recommended over username/password authentication.
        """
        response = self._request(
            "POST",
            "/auth/login",
            json_data={"username": username, "password": password},
        )
        auth_response = UmamiAuthResponse(**response)
        self.api_token = auth_response.token
        return auth_response

    def verify_token(self) -> dict[str, Any]:
        """Verify the current authentication token.

        Returns:
            User information if token is valid
        """
        return self._request("GET", "/auth/verify")

    # Website methods

    def get_websites(self) -> list[UmamiWebsite]:
        """Get all websites the user has access to.

        Returns:
            List of websites
        """
        response = self._request("GET", "/websites")
        websites = response.get("data", response) if isinstance(response, dict) else response
        return [UmamiWebsite(**w) for w in websites]

    def get_website(self, website_id: str) -> UmamiWebsite:
        """Get a specific website by ID.

        Args:
            website_id: The website ID

        Returns:
            Website details
        """
        response = self._request("GET", f"/websites/{website_id}")
        return UmamiWebsite(**response)

    # Stats methods

    def get_stats(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
    ) -> UmamiStats:
        """Get website statistics summary.

        Args:
            website_id: The website ID
            start_at: Start of the time range (default: 24 hours ago)
            end_at: End of the time range (default: now)

        Returns:
            Website statistics
        """
        if start_at is None:
            start_at = datetime.now() - timedelta(days=1)
        if end_at is None:
            end_at = datetime.now()

        params = {
            "startAt": int(start_at.timestamp() * 1000),
            "endAt": int(end_at.timestamp() * 1000),
        }

        response = self._request("GET", f"/websites/{website_id}/stats", params=params)
        return UmamiStats(**response)

    def get_active_visitors(self, website_id: str) -> int:
        """Get the number of currently active visitors.

        Args:
            website_id: The website ID

        Returns:
            Number of active visitors
        """
        response = self._request("GET", f"/websites/{website_id}/active")
        active = UmamiActiveVisitors(**response)
        return active.x

    # Pageviews methods

    def get_pageviews(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        unit: TimeUnit = TimeUnit.DAY,
        timezone: str = "UTC",
    ) -> UmamiPageviewsResponse:
        """Get pageviews over time.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            unit: Time unit for aggregation
            timezone: Timezone for the data

        Returns:
            Pageviews and sessions over time
        """
        if start_at is None:
            start_at = datetime.now() - timedelta(days=7)
        if end_at is None:
            end_at = datetime.now()

        params = {
            "startAt": int(start_at.timestamp() * 1000),
            "endAt": int(end_at.timestamp() * 1000),
            "unit": unit.value,
            "timezone": timezone,
        }

        response = self._request("GET", f"/websites/{website_id}/pageviews", params=params)
        return UmamiPageviewsResponse(**response)

    # Metrics methods

    def get_metrics(
        self,
        website_id: str,
        metric_type: MetricType,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get metrics for a specific type.

        Args:
            website_id: The website ID
            metric_type: Type of metric to retrieve
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of metrics
        """
        if start_at is None:
            start_at = datetime.now() - timedelta(days=7)
        if end_at is None:
            end_at = datetime.now()

        params = {
            "startAt": int(start_at.timestamp() * 1000),
            "endAt": int(end_at.timestamp() * 1000),
            "type": metric_type.value,
            "limit": limit,
        }

        response = self._request("GET", f"/websites/{website_id}/metrics", params=params)
        return [UmamiMetric(**m) for m in response]

    def get_top_pages(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiPageview]:
        """Get top pages by pageviews.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of top pages
        """
        metrics = self.get_metrics(
            website_id, MetricType.URL, start_at, end_at, limit
        )
        return [UmamiPageview(x=m.x, y=m.y) for m in metrics]

    def get_top_referrers(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get top referrers.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of top referrers
        """
        return self.get_metrics(
            website_id, MetricType.REFERRER, start_at, end_at, limit
        )

    def get_browsers(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get browser usage statistics.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of browser metrics
        """
        return self.get_metrics(
            website_id, MetricType.BROWSER, start_at, end_at, limit
        )

    def get_operating_systems(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get operating system usage statistics.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of OS metrics
        """
        return self.get_metrics(
            website_id, MetricType.OS, start_at, end_at, limit
        )

    def get_devices(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get device type statistics.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of device metrics
        """
        return self.get_metrics(
            website_id, MetricType.DEVICE, start_at, end_at, limit
        )

    def get_countries(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiMetric]:
        """Get visitor country statistics.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of country metrics
        """
        return self.get_metrics(
            website_id, MetricType.COUNTRY, start_at, end_at, limit
        )

    def get_events(
        self,
        website_id: str,
        start_at: datetime | None = None,
        end_at: datetime | None = None,
        limit: int = 10,
    ) -> list[UmamiEvent]:
        """Get custom event statistics.

        Args:
            website_id: The website ID
            start_at: Start of the time range
            end_at: End of the time range
            limit: Maximum number of results

        Returns:
            List of events
        """
        metrics = self.get_metrics(
            website_id, MetricType.EVENT, start_at, end_at, limit
        )
        return [UmamiEvent(x=m.x, y=m.y) for m in metrics]

    # Utility methods

    def format_stats_report(self, stats: UmamiStats) -> str:
        """Format statistics as a human-readable report.

        Args:
            stats: Statistics to format

        Returns:
            Formatted report string
        """
        bounce_rate = (stats.bounces / stats.visits * 100) if stats.visits > 0 else 0
        avg_time = stats.total_time / stats.visits if stats.visits > 0 else 0

        return f"""Website Statistics Report
========================
Pageviews: {stats.pageviews:,}
Unique Visitors: {stats.visitors:,}
Total Visits: {stats.visits:,}
Bounce Rate: {bounce_rate:.1f}%
Average Time on Site: {avg_time:.1f} seconds
"""

    def format_metrics_report(
        self,
        metrics: list[UmamiMetric],
        title: str = "Metrics Report",
    ) -> str:
        """Format metrics as a human-readable report.

        Args:
            metrics: Metrics to format
            title: Report title

        Returns:
            Formatted report string
        """
        lines = [title, "=" * len(title)]
        for m in metrics:
            lines.append(f"  {m.x}: {m.y:,}")
        return "\n".join(lines)

    def close(self) -> None:
        """Close the HTTP client connection."""
        self._client.close()

    def __enter__(self) -> "UmamiClient":
        """Context manager entry."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Context manager exit."""
        self.close()
