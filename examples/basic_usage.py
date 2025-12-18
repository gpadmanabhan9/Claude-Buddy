#!/usr/bin/env python3
"""Basic usage examples for the Umami Langflow Connector.

This script demonstrates how to use the Umami API client
to fetch analytics data from your Umami instance.
"""

import os
from datetime import datetime, timedelta

from umami_langflow import UmamiClient

# Configuration - set these via environment variables or modify directly
BASE_URL = os.getenv("UMAMI_BASE_URL", "https://analytics.example.com")
API_TOKEN = os.getenv("UMAMI_API_TOKEN", "your-api-token")
WEBSITE_ID = os.getenv("UMAMI_WEBSITE_ID", "your-website-id")


def main():
    """Run basic examples."""
    # Create client with context manager for automatic cleanup
    with UmamiClient(base_url=BASE_URL, api_token=API_TOKEN) as client:
        print("=" * 50)
        print("Umami Analytics - Basic Usage Examples")
        print("=" * 50)

        # Example 1: Get website statistics
        print("\n--- Website Statistics (Last 7 Days) ---")
        try:
            stats = client.get_stats(WEBSITE_ID)
            print(client.format_stats_report(stats))
        except Exception as e:
            print(f"Error fetching stats: {e}")

        # Example 2: Get active visitors
        print("\n--- Active Visitors ---")
        try:
            active = client.get_active_visitors(WEBSITE_ID)
            print(f"Currently active: {active} visitor(s)")
        except Exception as e:
            print(f"Error fetching active visitors: {e}")

        # Example 3: Get top pages
        print("\n--- Top 5 Pages ---")
        try:
            pages = client.get_top_pages(WEBSITE_ID, limit=5)
            for i, page in enumerate(pages, 1):
                print(f"  {i}. {page.x}: {page.y:,} views")
        except Exception as e:
            print(f"Error fetching top pages: {e}")

        # Example 4: Get browser metrics
        print("\n--- Browser Usage ---")
        try:
            browsers = client.get_browsers(WEBSITE_ID, limit=5)
            for browser in browsers:
                print(f"  {browser.x}: {browser.y:,}")
        except Exception as e:
            print(f"Error fetching browsers: {e}")

        # Example 5: Get device breakdown
        print("\n--- Device Types ---")
        try:
            devices = client.get_devices(WEBSITE_ID)
            for device in devices:
                print(f"  {device.x}: {device.y:,}")
        except Exception as e:
            print(f"Error fetching devices: {e}")

        # Example 6: Get country distribution
        print("\n--- Top Countries ---")
        try:
            countries = client.get_countries(WEBSITE_ID, limit=5)
            for country in countries:
                print(f"  {country.x}: {country.y:,}")
        except Exception as e:
            print(f"Error fetching countries: {e}")

        # Example 7: Custom date range
        print("\n--- Stats for Last 30 Days ---")
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            stats_30d = client.get_stats(WEBSITE_ID, start_date, end_date)
            print(f"  Pageviews: {stats_30d.pageviews:,}")
            print(f"  Visitors: {stats_30d.visitors:,}")
        except Exception as e:
            print(f"Error fetching 30-day stats: {e}")

        # Example 8: Get custom events
        print("\n--- Custom Events ---")
        try:
            events = client.get_events(WEBSITE_ID, limit=5)
            if events:
                for event in events:
                    print(f"  {event.x}: {event.y:,} occurrences")
            else:
                print("  No custom events tracked")
        except Exception as e:
            print(f"Error fetching events: {e}")

        print("\n" + "=" * 50)
        print("Examples completed!")


if __name__ == "__main__":
    main()
