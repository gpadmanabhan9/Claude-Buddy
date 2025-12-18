"""Pydantic models for Umami API responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class UmamiWebsite(BaseModel):
    """Represents a website tracked by Umami."""

    id: str
    name: str
    domain: str
    share_id: str | None = None
    reset_at: datetime | None = None
    created_at: datetime | None = Field(default=None, alias="createdAt")

    class Config:
        populate_by_name = True


class UmamiStats(BaseModel):
    """Website statistics summary."""

    pageviews: int = Field(default=0, description="Total page views")
    visitors: int = Field(default=0, description="Unique visitors")
    visits: int = Field(default=0, description="Total visits/sessions")
    bounces: int = Field(default=0, description="Number of bounces")
    total_time: int = Field(default=0, alias="totaltime", description="Total time spent in seconds")

    class Config:
        populate_by_name = True


class UmamiPageview(BaseModel):
    """Represents pageview data."""

    x: str = Field(description="URL path or page identifier")
    y: int = Field(description="Count/value")


class UmamiEvent(BaseModel):
    """Represents a custom event."""

    x: str = Field(description="Event name")
    y: int = Field(description="Event count")


class UmamiSession(BaseModel):
    """Represents session/visitor data."""

    id: str
    website_id: str = Field(alias="websiteId")
    hostname: str | None = None
    browser: str | None = None
    os: str | None = None
    device: str | None = None
    screen: str | None = None
    language: str | None = None
    country: str | None = None
    subdivision1: str | None = None
    city: str | None = None
    created_at: datetime | None = Field(default=None, alias="createdAt")

    class Config:
        populate_by_name = True


class UmamiMetric(BaseModel):
    """Generic metric data point."""

    x: str = Field(description="Metric label/name")
    y: int = Field(description="Metric value")


class UmamiPageviewsResponse(BaseModel):
    """Response for pageviews over time."""

    pageviews: list[dict[str, Any]]
    sessions: list[dict[str, Any]]


class UmamiActiveVisitors(BaseModel):
    """Active visitors count."""

    x: int = Field(description="Number of active visitors")


class UmamiAuthResponse(BaseModel):
    """Authentication response from Umami."""

    token: str
    user: dict[str, Any]
