"""Tests for the Umami API client."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

from umami_langflow.client import UmamiClient
from umami_langflow.client.models import UmamiStats, UmamiMetric, UmamiPageview


class TestUmamiClient:
    """Test suite for UmamiClient."""

    def test_client_initialization(self):
        """Test client initializes with correct parameters."""
        client = UmamiClient(
            base_url="https://analytics.example.com",
            api_token="test-token"
        )
        assert client.base_url == "https://analytics.example.com"
        assert client.api_token == "test-token"
        client.close()

    def test_client_strips_trailing_slash(self):
        """Test that trailing slashes are stripped from base URL."""
        client = UmamiClient(
            base_url="https://analytics.example.com/",
            api_token="test-token"
        )
        assert client.base_url == "https://analytics.example.com"
        client.close()

    def test_headers_include_auth_token(self):
        """Test that headers include authorization when token is set."""
        client = UmamiClient(
            base_url="https://analytics.example.com",
            api_token="test-token"
        )
        headers = client._get_headers()
        assert headers["Authorization"] == "Bearer test-token"
        client.close()

    def test_headers_no_auth_without_token(self):
        """Test that headers don't include auth when no token."""
        client = UmamiClient(base_url="https://analytics.example.com")
        headers = client._get_headers()
        assert "Authorization" not in headers
        client.close()

    def test_context_manager(self):
        """Test client works as context manager."""
        with UmamiClient(base_url="https://analytics.example.com") as client:
            assert client.base_url == "https://analytics.example.com"


class TestUmamiModels:
    """Test suite for Pydantic models."""

    def test_stats_model(self):
        """Test UmamiStats model."""
        stats = UmamiStats(
            pageviews=1000,
            visitors=500,
            visits=600,
            bounces=100,
            totaltime=30000
        )
        assert stats.pageviews == 1000
        assert stats.visitors == 500
        assert stats.visits == 600
        assert stats.bounces == 100
        assert stats.total_time == 30000

    def test_stats_model_defaults(self):
        """Test UmamiStats model with defaults."""
        stats = UmamiStats()
        assert stats.pageviews == 0
        assert stats.visitors == 0
        assert stats.visits == 0
        assert stats.bounces == 0
        assert stats.total_time == 0

    def test_metric_model(self):
        """Test UmamiMetric model."""
        metric = UmamiMetric(x="Chrome", y=500)
        assert metric.x == "Chrome"
        assert metric.y == 500

    def test_pageview_model(self):
        """Test UmamiPageview model."""
        pageview = UmamiPageview(x="/home", y=1000)
        assert pageview.x == "/home"
        assert pageview.y == 1000


class TestFormatMethods:
    """Test suite for formatting methods."""

    def test_format_stats_report(self):
        """Test stats formatting."""
        client = UmamiClient(base_url="https://analytics.example.com")
        stats = UmamiStats(
            pageviews=1000,
            visitors=500,
            visits=600,
            bounces=100,
            totaltime=30000
        )
        report = client.format_stats_report(stats)
        assert "Pageviews: 1,000" in report
        assert "Unique Visitors: 500" in report
        assert "Total Visits: 600" in report
        client.close()

    def test_format_stats_report_zero_visits(self):
        """Test stats formatting with zero visits (avoid division by zero)."""
        client = UmamiClient(base_url="https://analytics.example.com")
        stats = UmamiStats(pageviews=0, visitors=0, visits=0, bounces=0, totaltime=0)
        report = client.format_stats_report(stats)
        assert "Bounce Rate: 0.0%" in report
        client.close()

    def test_format_metrics_report(self):
        """Test metrics formatting."""
        client = UmamiClient(base_url="https://analytics.example.com")
        metrics = [
            UmamiMetric(x="Chrome", y=500),
            UmamiMetric(x="Firefox", y=300),
        ]
        report = client.format_metrics_report(metrics, "Browser Stats")
        assert "Browser Stats" in report
        assert "Chrome: 500" in report
        assert "Firefox: 300" in report
        client.close()
