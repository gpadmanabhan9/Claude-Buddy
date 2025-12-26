"""MCP Server module.

MCP (Model Context Protocol) Servers provide a standardized way to connect
to external tools and resources.
"""

from .base import MCPMessage, MCPServerConnector, MCPTransport
from .catalog import (
    MCPServerCatalog,
    MCPServerTemplate,
    get_mcp_catalog,
)

__all__ = [
    # Base
    "MCPServerConnector",
    "MCPTransport",
    "MCPMessage",
    # Catalog
    "MCPServerCatalog",
    "MCPServerTemplate",
    "get_mcp_catalog",
]
