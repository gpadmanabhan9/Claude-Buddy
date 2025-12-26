"""Standard Integration Interface for the v2 Platform.

This module provides a comprehensive integration framework supporting:

- **System Connectors**: Pre-defined enterprise system integrations with
  catalog-defined actions and authentication methods. Multiple instances
  of each system (e.g., QNXT Sandbox, QNXT Production) can be configured.

- **Data Connectors**: Database (PostgreSQL, MySQL, MongoDB, etc.) and
  blob storage (S3, Azure Blob, GCS) connectors for data access.

- **Custom Tools**: User-defined API integrations based on OpenAPI
  specifications or manual configuration.

- **MCP Servers**: Model Context Protocol server integrations for
  connecting to external tools and resources.

All integrations are first-class entities within an organization and can
be reused across Agents, Workflows, Knowledge Hub datasets, and other
platform touchpoints.

Example Usage:
    ```python
    from integrations import (
        get_registry,
        get_factory,
        IntegrationInstance,
        AuthenticationConfig,
        AuthenticationType,
    )
    from integrations.connectors import PostgreSQLConnector

    # Register a connector
    registry = get_registry()
    catalog_entry = registry.register(PostgreSQLConnector)

    # Create an instance
    instance = IntegrationInstance(
        catalog_entry_id=catalog_entry.id,
        organization_id=org_id,
        name="Production Database",
        config={"host": "db.example.com", "port": 5432, "database": "prod"},
        auth_config=AuthenticationConfig(
            auth_type=AuthenticationType.BASIC_AUTH,
            credentials={"username": "app", "password": "secret"},
        ),
    )

    # Create and use the connector
    factory = get_factory()
    connector = factory.create(instance)

    async with connector:
        result = await connector.execute_query("SELECT * FROM users LIMIT 10")
    ```
"""

# Core exports
from .core import (
    # Base classes
    ActionExecutionError,
    AuthenticationError,
    BaseCustomTool,
    BaseDataConnector,
    BaseIntegration,
    BaseMCPServer,
    BaseSystemConnector,
    ConfigurationError,
    ConnectionError,
    IntegrationError,
    # Models
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    ActionParameter,
    ActionParameterType,
    AuthenticationConfig,
    AuthenticationType,
    DataConnectorType,
    IntegrationCatalogEntry,
    IntegrationFactory,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationRegistry,
    IntegrationStatus,
    IntegrationType,
    TouchpointBinding,
    TouchpointType,
    # Registry
    get_factory,
    get_registry,
    register_integration,
)

# Authentication exports
from .core.auth import (
    ApiKeyAuthProvider,
    ApiKeyLocation,
    AuthProvider,
    AuthProviderFactory,
    BasicAuthProvider,
    BearerTokenAuthProvider,
    CredentialStore,
    InMemoryCredentialStore,
    NoAuthProvider,
    OAuth2AuthorizationCodeProvider,
    OAuth2ClientCredentialsProvider,
    OAuth2PKCEProvider,
)

# Connector exports
from .connectors import (
    # System Connectors
    SystemConnector,
    SystemConnectorCatalog,
    SystemConnectorInstanceManager,
    get_instance_manager,
    get_system_connector_catalog,
    register_system_connector,
    # Data Connectors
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
    # Custom Tools
    CustomTool,
    OpenAPIParseError,
    OpenAPIParser,
    load_openapi_from_url,
    parse_openapi_spec,
    # MCP Servers
    MCPServerCatalog,
    MCPServerConnector,
    MCPServerTemplate,
    MCPTransport,
    get_mcp_catalog,
)

# Platform exports
from .platform import (
    AgentIntegrationHandler,
    IntegrationToolDefinition,
    IntegrationUsageMetrics,
    KnowledgeHubIntegrationHandler,
    OrganizationIntegrationManager,
    OrganizationIntegrationSettings,
    TouchpointContext,
    TouchpointHandlerRegistry,
    TouchpointIntegrationHandler,
    WorkflowIntegrationHandler,
    get_touchpoint_handler_registry,
)

__version__ = "1.0.0"

__all__ = [
    # Version
    "__version__",
    # Core - Base classes
    "BaseIntegration",
    "BaseSystemConnector",
    "BaseDataConnector",
    "BaseCustomTool",
    "BaseMCPServer",
    # Core - Exceptions
    "IntegrationError",
    "AuthenticationError",
    "ConfigurationError",
    "ActionExecutionError",
    "ConnectionError",
    # Core - Models
    "IntegrationType",
    "IntegrationStatus",
    "AuthenticationType",
    "DataConnectorType",
    "ActionParameterType",
    "TouchpointType",
    "AuthenticationConfig",
    "ActionParameter",
    "ActionDefinition",
    "IntegrationMetadata",
    "IntegrationCatalogEntry",
    "IntegrationInstance",
    "TouchpointBinding",
    "ActionExecutionRequest",
    "ActionExecutionResult",
    # Core - Registry
    "IntegrationRegistry",
    "IntegrationFactory",
    "get_registry",
    "get_factory",
    "register_integration",
    # Auth - Providers
    "AuthProvider",
    "NoAuthProvider",
    "AuthProviderFactory",
    "ApiKeyAuthProvider",
    "ApiKeyLocation",
    "BasicAuthProvider",
    "BearerTokenAuthProvider",
    "OAuth2ClientCredentialsProvider",
    "OAuth2AuthorizationCodeProvider",
    "OAuth2PKCEProvider",
    # Auth - Credentials
    "CredentialStore",
    "InMemoryCredentialStore",
    # Connectors - System
    "SystemConnector",
    "SystemConnectorCatalog",
    "SystemConnectorInstanceManager",
    "get_system_connector_catalog",
    "get_instance_manager",
    "register_system_connector",
    # Connectors - Data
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
    # Connectors - Custom
    "CustomTool",
    "OpenAPIParser",
    "OpenAPIParseError",
    "parse_openapi_spec",
    "load_openapi_from_url",
    # Connectors - MCP
    "MCPServerConnector",
    "MCPTransport",
    "MCPServerCatalog",
    "MCPServerTemplate",
    "get_mcp_catalog",
    # Platform - Organization
    "OrganizationIntegrationManager",
    "OrganizationIntegrationSettings",
    "IntegrationUsageMetrics",
    # Platform - Touchpoints
    "TouchpointContext",
    "TouchpointIntegrationHandler",
    "IntegrationToolDefinition",
    "AgentIntegrationHandler",
    "WorkflowIntegrationHandler",
    "KnowledgeHubIntegrationHandler",
    "TouchpointHandlerRegistry",
    "get_touchpoint_handler_registry",
]
