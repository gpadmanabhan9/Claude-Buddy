# Umami Langflow Connector

A Langflow connector for [Umami Analytics](https://umami.is/) - fetch website analytics data in your AI workflows.

## Features

- **Umami API Client**: Full-featured Python client for Umami Analytics API
- **Langflow Components**: Ready-to-use custom components for Langflow
  - `Umami Stats`: Get pageviews, visitors, bounces, and more
  - `Umami Metrics`: Get browser, OS, device, country, and referrer data
  - `Umami Top Pages`: Get your most visited pages
  - `Umami Events`: Get custom event tracking data

## Installation

```bash
pip install umami-langflow-connector
```

Or install from source:

```bash
git clone https://github.com/Claude-Buddy/umami-langflow-connector.git
cd umami-langflow-connector
pip install -e .
```

## Quick Start

### Using the API Client

```python
from umami_langflow import UmamiClient

# Initialize with API token (recommended)
client = UmamiClient(
    base_url="https://analytics.example.com",
    api_token="your-api-token"
)

# Get website statistics
stats = client.get_stats("your-website-id")
print(f"Pageviews: {stats.pageviews}")
print(f"Visitors: {stats.visitors}")

# Get top pages
pages = client.get_top_pages("your-website-id", limit=5)
for page in pages:
    print(f"{page.x}: {page.y} views")

# Get browser metrics
browsers = client.get_browsers("your-website-id")
for browser in browsers:
    print(f"{browser.x}: {browser.y}")

# Clean up
client.close()
```

### Using Context Manager

```python
from umami_langflow import UmamiClient
from datetime import datetime, timedelta

with UmamiClient(base_url="https://analytics.example.com", api_token="token") as client:
    # Get stats for last 30 days
    start = datetime.now() - timedelta(days=30)
    end = datetime.now()

    stats = client.get_stats("website-id", start, end)
    print(client.format_stats_report(stats))
```

### Using with Langflow

1. Install the package in your Langflow environment
2. The components will automatically appear in Langflow's component sidebar
3. Drag and drop the Umami components into your flow
4. Configure with your Umami URL, API token, and website ID

## Components

### Umami Stats

Retrieves website statistics including:
- Pageviews
- Unique visitors
- Total visits
- Bounce rate
- Average time on site
- Currently active visitors (optional)

**Outputs:**
- `Stats Text`: Human-readable statistics report
- `Stats Data`: Structured data for further processing

### Umami Metrics

Retrieves various metrics:
- Browser usage
- Operating systems
- Device types
- Countries/regions/cities
- Languages
- Referrers
- Screen sizes

**Outputs:**
- `Metrics Text`: Formatted metrics report
- `Metrics Data`: Structured data with metrics list

### Umami Top Pages

Retrieves the most visited pages:
- URL paths
- Pageview counts

**Outputs:**
- `Pages Text`: Ranked list of top pages
- `Pages Data`: Structured data with page list

### Umami Events

Retrieves custom event data:
- Event names
- Event counts

**Outputs:**
- `Events Text`: Formatted events report
- `Events Data`: Structured data with event list

## API Client Reference

### Authentication

```python
# Option 1: API Token (recommended)
client = UmamiClient(base_url="https://...", api_token="your-token")

# Option 2: Username/Password
client = UmamiClient(base_url="https://...")
client.authenticate("username", "password")
```

### Available Methods

| Method | Description |
|--------|-------------|
| `get_websites()` | List all accessible websites |
| `get_website(id)` | Get website details |
| `get_stats(id, start, end)` | Get statistics summary |
| `get_active_visitors(id)` | Get current active visitors |
| `get_pageviews(id, start, end, unit)` | Get pageviews over time |
| `get_metrics(id, type, start, end, limit)` | Get metrics by type |
| `get_top_pages(id, start, end, limit)` | Get top pages |
| `get_top_referrers(id, start, end, limit)` | Get top referrers |
| `get_browsers(id, start, end, limit)` | Get browser stats |
| `get_operating_systems(id, start, end, limit)` | Get OS stats |
| `get_devices(id, start, end, limit)` | Get device stats |
| `get_countries(id, start, end, limit)` | Get country stats |
| `get_events(id, start, end, limit)` | Get custom events |

### Metric Types

- `url` - Page URLs
- `referrer` - Traffic sources
- `browser` - Browser types
- `os` - Operating systems
- `device` - Device types (desktop, mobile, tablet)
- `country` - Visitor countries
- `region` - Visitor regions
- `city` - Visitor cities
- `language` - Browser languages
- `screen` - Screen resolutions
- `event` - Custom events
- `query` - Query parameters
- `title` - Page titles

## Configuration

### Environment Variables

You can set these environment variables for default configuration:

```bash
UMAMI_BASE_URL=https://analytics.example.com
UMAMI_API_TOKEN=your-api-token
UMAMI_WEBSITE_ID=your-website-id
```

### Getting an API Token

1. Log into your Umami dashboard
2. Go to Settings > API Keys
3. Create a new API key
4. Copy the token and use it in your configuration

## Development

```bash
# Clone the repository
git clone https://github.com/Claude-Buddy/umami-langflow-connector.git
cd umami-langflow-connector

# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run linting
ruff check .

# Run type checking
mypy src/
```

## License

MIT License - see [LICENSE](LICENSE) for details.
