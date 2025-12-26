"""Connectors module.

This module provides all connector types:
- System Connectors: Pre-defined enterprise system integrations
- Data Connectors: Database and storage integrations
- Custom Tools: User-defined API integrations
- MCP Servers: Model Context Protocol server integrations
"""

from .custom import (
    CustomTool,
    OpenAPIParseError,
    OpenAPIParser,
    load_openapi_from_url,
    parse_openapi_spec,
)
from .data import (
    AzureBlobConnector,
    DataConnector,
    GCSConnector,
    MongoDBConnector,
    MSSQLConnector,
    MySQLConnector,
    PostgreSQLConnector,
    S3Connector,
    SQLDatabaseConnector,
    StorageConnector,
)
from .mcp import (
    MCPServerCatalog,
    MCPServerConnector,
    MCPServerTemplate,
    MCPTransport,
    get_mcp_catalog,
)
from .system import (
    SystemConnector,
    SystemConnectorCatalog,
    SystemConnectorInstanceManager,
    get_instance_manager,
    get_system_connector_catalog,
    register_system_connector,
)

__all__ = [
    # System Connectors
    "SystemConnector",
    "SystemConnectorCatalog",
    "SystemConnectorInstanceManager",
    "get_system_connector_catalog",
    "get_instance_manager",
    "register_system_connector",
    # Data Connectors
    "DataConnector",
    "SQLDatabaseConnector",
    "PostgreSQLConnector",
    "MySQLConnector",
    "MSSQLConnector",
    "MongoDBConnector",
    "StorageConnector",
    "S3Connector",
    "AzureBlobConnector",
    "GCSConnector",
    # Custom Tools
    "CustomTool",
    "OpenAPIParser",
    "OpenAPIParseError",
    "parse_openapi_spec",
    "load_openapi_from_url",
    # MCP Servers
    "MCPServerConnector",
    "MCPTransport",
    "MCPServerCatalog",
    "MCPServerTemplate",
    "get_mcp_catalog",
]
