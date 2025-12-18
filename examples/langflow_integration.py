#!/usr/bin/env python3
"""Example of programmatic Langflow integration.

This script shows how to use the Umami components
programmatically without the Langflow UI.
"""

import os

# Note: These imports require langflow to be installed
# pip install langflow
try:
    from umami_langflow.components import (
        UmamiStatsComponent,
        UmamiMetricsComponent,
        UmamiTopPagesComponent,
        UmamiEventsComponent,
    )
    LANGFLOW_AVAILABLE = True
except ImportError:
    LANGFLOW_AVAILABLE = False
    print("Note: Langflow not installed. Install with: pip install langflow")


def example_stats_component():
    """Example using the stats component."""
    if not LANGFLOW_AVAILABLE:
        print("Skipping - Langflow not installed")
        return

    component = UmamiStatsComponent()

    # Configure the component
    component.api_token = os.getenv("UMAMI_API_TOKEN", "your-token")
    component.base_url = os.getenv("UMAMI_BASE_URL", "https://analytics.example.com")
    component.website_id = os.getenv("UMAMI_WEBSITE_ID", "your-website-id")
    component.time_range = "7d"
    component.include_active = True

    # Get outputs
    print("\n--- Stats Component Output ---")
    try:
        stats_text = component.get_stats_text()
        print(stats_text)

        stats_data = component.get_stats_data()
        print(f"\nStructured data: {stats_data.data}")
    except Exception as e:
        print(f"Error: {e}")


def example_metrics_component():
    """Example using the metrics component."""
    if not LANGFLOW_AVAILABLE:
        print("Skipping - Langflow not installed")
        return

    component = UmamiMetricsComponent()

    # Configure the component
    component.api_token = os.getenv("UMAMI_API_TOKEN", "your-token")
    component.base_url = os.getenv("UMAMI_BASE_URL", "https://analytics.example.com")
    component.website_id = os.getenv("UMAMI_WEBSITE_ID", "your-website-id")
    component.time_range = "30d"
    component.metric_type = "country"
    component.limit = 10

    # Get outputs
    print("\n--- Metrics Component Output ---")
    try:
        metrics_text = component.get_metrics_text()
        print(metrics_text)
    except Exception as e:
        print(f"Error: {e}")


def example_pages_component():
    """Example using the top pages component."""
    if not LANGFLOW_AVAILABLE:
        print("Skipping - Langflow not installed")
        return

    component = UmamiTopPagesComponent()

    # Configure the component
    component.api_token = os.getenv("UMAMI_API_TOKEN", "your-token")
    component.base_url = os.getenv("UMAMI_BASE_URL", "https://analytics.example.com")
    component.website_id = os.getenv("UMAMI_WEBSITE_ID", "your-website-id")
    component.time_range = "7d"
    component.limit = 5

    # Get outputs
    print("\n--- Top Pages Component Output ---")
    try:
        pages_text = component.get_pages_text()
        print(pages_text)
    except Exception as e:
        print(f"Error: {e}")


def main():
    """Run Langflow component examples."""
    print("=" * 50)
    print("Umami Langflow Components - Examples")
    print("=" * 50)

    example_stats_component()
    example_metrics_component()
    example_pages_component()

    print("\n" + "=" * 50)


if __name__ == "__main__":
    main()
