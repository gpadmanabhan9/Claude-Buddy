"""Database connector implementations.

This module provides connectors for relational and NoSQL databases.
"""

from abc import abstractmethod
from typing import Any, Optional
from urllib.parse import quote_plus

from ...core.auth import AuthProviderFactory
from ...core.base import (
    ActionExecutionError,
    AuthenticationError,
    ConfigurationError,
    ConnectionError,
)
from ...core.models import (
    ActionDefinition,
    ActionParameter,
    ActionParameterType,
    AuthenticationType,
    DataConnectorType,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationStatus,
)
from .base import DataConnector


class SQLDatabaseConnector(DataConnector):
    """Base class for SQL database connectors.

    Provides common functionality for relational databases including
    connection string building, query execution, and schema discovery.
    """

    # Connection configuration
    DEFAULT_PORT: int = 5432
    DRIVER: str = "postgresql"

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the SQL database connector."""
        super().__init__(instance, catalog_entry)
        self._engine: Any = None
        self._session_factory: Any = None

    @classmethod
    def get_config_schema(cls) -> dict[str, Any]:
        """Get the configuration schema for SQL databases."""
        return {
            "type": "object",
            "required": ["host", "database"],
            "properties": {
                "host": {
                    "type": "string",
                    "description": "Database host address",
                },
                "port": {
                    "type": "integer",
                    "description": "Database port",
                    "default": cls.DEFAULT_PORT,
                },
                "database": {
                    "type": "string",
                    "description": "Database name",
                },
                "schema": {
                    "type": "string",
                    "description": "Default schema (optional)",
                },
                "ssl_mode": {
                    "type": "string",
                    "enum": ["disable", "allow", "prefer", "require", "verify-ca", "verify-full"],
                    "default": "prefer",
                },
                "connection_timeout": {
                    "type": "integer",
                    "description": "Connection timeout in seconds",
                    "default": 30,
                },
                "query_timeout": {
                    "type": "integer",
                    "description": "Query timeout in seconds",
                    "default": 60,
                },
                "pool_size": {
                    "type": "integer",
                    "description": "Connection pool size",
                    "default": 5,
                },
            },
        }

    @classmethod
    def get_supported_auth_types(cls) -> list[AuthenticationType]:
        """SQL databases typically use basic auth."""
        return [AuthenticationType.BASIC_AUTH]

    def _build_connection_string(self) -> str:
        """Build the database connection string.

        Returns:
            Database connection URL
        """
        config = self._instance.config
        auth = self._instance.auth_config

        host = config.get("host")
        port = config.get("port", self.DEFAULT_PORT)
        database = config.get("database")

        # Get credentials
        username = ""
        password = ""
        if auth and auth.credentials:
            username = auth.credentials.get("username", "")
            password = auth.credentials.get("password", "")

        # URL encode credentials
        if username:
            username = quote_plus(username)
        if password:
            password = quote_plus(password)

        # Build connection string
        if username and password:
            return f"{self.DRIVER}://{username}:{password}@{host}:{port}/{database}"
        elif username:
            return f"{self.DRIVER}://{username}@{host}:{port}/{database}"
        else:
            return f"{self.DRIVER}://{host}:{port}/{database}"

    async def connect(self) -> None:
        """Connect to the database."""
        # Validate configuration
        is_valid, errors = await self.validate_config()
        if not is_valid:
            raise ConfigurationError(
                f"Invalid configuration: {', '.join(errors)}",
                code="INVALID_CONFIG",
            )

        try:
            # Build connection string
            connection_string = self._build_connection_string()

            # Note: In a real implementation, you would use an async database driver
            # like asyncpg, aiomysql, etc. This is a placeholder for the interface.
            # The actual connection logic would be:
            # self._engine = create_async_engine(connection_string, ...)

            self._is_connected = True
            self.update_status(IntegrationStatus.ACTIVE)

        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to database: {str(e)}",
                code="CONNECTION_FAILED",
            )

    async def disconnect(self) -> None:
        """Disconnect from the database."""
        if self._engine:
            # await self._engine.dispose()
            self._engine = None

        self._is_connected = False
        self.update_status(IntegrationStatus.INACTIVE)

    async def test_connection(self) -> tuple[bool, str]:
        """Test the database connection."""
        try:
            # Execute a simple query
            result = await self.execute_query("SELECT 1")
            return True, "Connection successful"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    async def execute_query(
        self,
        query: str,
        parameters: Optional[dict[str, Any]] = None,
    ) -> Any:
        """Execute a SQL query.

        Args:
            query: SQL query to execute
            parameters: Query parameters

        Returns:
            Query results as list of dictionaries
        """
        if not self._is_connected:
            raise ActionExecutionError(
                "Not connected to database",
                code="NOT_CONNECTED",
            )

        # Note: This is a placeholder. Real implementation would use:
        # async with self._engine.connect() as conn:
        #     result = await conn.execute(text(query), parameters or {})
        #     return [dict(row) for row in result.fetchall()]

        # Placeholder return
        return []

    async def list_resources(self) -> list[dict[str, Any]]:
        """List database tables.

        Returns:
            List of table information
        """
        # Standard SQL query for table listing
        # Override in subclasses for database-specific queries
        query = """
            SELECT table_schema, table_name, table_type
            FROM information_schema.tables
            WHERE table_schema NOT IN ('information_schema', 'pg_catalog')
            ORDER BY table_schema, table_name
        """
        try:
            results = await self.execute_query(query)
            return [
                {
                    "name": row.get("table_name"),
                    "schema": row.get("table_schema"),
                    "type": row.get("table_type"),
                }
                for row in results
            ]
        except Exception:
            return []

    async def get_resource_schema(
        self,
        resource_name: str,
    ) -> dict[str, Any]:
        """Get table schema.

        Args:
            resource_name: Table name

        Returns:
            Table schema information
        """
        query = """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = :table_name
            ORDER BY ordinal_position
        """
        results = await self.execute_query(query, {"table_name": resource_name})
        return {
            "table_name": resource_name,
            "columns": [
                {
                    "name": row.get("column_name"),
                    "type": row.get("data_type"),
                    "nullable": row.get("is_nullable") == "YES",
                    "default": row.get("column_default"),
                }
                for row in results
            ],
        }


class PostgreSQLConnector(SQLDatabaseConnector):
    """PostgreSQL database connector."""

    CONNECTOR_TYPE = DataConnectorType.POSTGRESQL
    CONNECTOR_DISPLAY_NAME = "PostgreSQL"
    DEFAULT_PORT = 5432
    DRIVER = "postgresql+asyncpg"


class MySQLConnector(SQLDatabaseConnector):
    """MySQL database connector."""

    CONNECTOR_TYPE = DataConnectorType.MYSQL
    CONNECTOR_DISPLAY_NAME = "MySQL"
    DEFAULT_PORT = 3306
    DRIVER = "mysql+aiomysql"

    async def list_resources(self) -> list[dict[str, Any]]:
        """List MySQL tables."""
        query = "SHOW TABLES"
        results = await self.execute_query(query)
        return [{"name": list(row.values())[0], "type": "TABLE"} for row in results]


class MSSQLConnector(SQLDatabaseConnector):
    """Microsoft SQL Server connector."""

    CONNECTOR_TYPE = DataConnectorType.MSSQL
    CONNECTOR_DISPLAY_NAME = "Microsoft SQL Server"
    DEFAULT_PORT = 1433
    DRIVER = "mssql+aioodbc"


class MongoDBConnector(DataConnector):
    """MongoDB NoSQL database connector."""

    CONNECTOR_TYPE = DataConnectorType.MONGODB
    CONNECTOR_DISPLAY_NAME = "MongoDB"
    DEFAULT_PORT = 27017

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize MongoDB connector."""
        super().__init__(instance, catalog_entry)
        self._client: Any = None
        self._database: Any = None

    @classmethod
    def get_config_schema(cls) -> dict[str, Any]:
        """Get MongoDB configuration schema."""
        return {
            "type": "object",
            "required": ["host", "database"],
            "properties": {
                "host": {
                    "type": "string",
                    "description": "MongoDB host or connection string",
                },
                "port": {
                    "type": "integer",
                    "description": "MongoDB port",
                    "default": 27017,
                },
                "database": {
                    "type": "string",
                    "description": "Database name",
                },
                "replica_set": {
                    "type": "string",
                    "description": "Replica set name (optional)",
                },
                "auth_source": {
                    "type": "string",
                    "description": "Authentication database",
                    "default": "admin",
                },
                "tls": {
                    "type": "boolean",
                    "description": "Enable TLS/SSL",
                    "default": False,
                },
            },
        }

    @classmethod
    def get_base_actions(cls) -> list[ActionDefinition]:
        """Get MongoDB-specific actions."""
        actions = super().get_base_actions()
        actions.extend([
            ActionDefinition(
                name="find",
                display_name="Find Documents",
                description="Find documents in a collection",
                category="data",
                parameters=[
                    ActionParameter(
                        name="collection",
                        param_type=ActionParameterType.STRING,
                        description="Collection name",
                        required=True,
                    ),
                    ActionParameter(
                        name="filter",
                        param_type=ActionParameterType.OBJECT,
                        description="Query filter",
                        required=False,
                    ),
                    ActionParameter(
                        name="projection",
                        param_type=ActionParameterType.OBJECT,
                        description="Fields to include/exclude",
                        required=False,
                    ),
                    ActionParameter(
                        name="limit",
                        param_type=ActionParameterType.INTEGER,
                        description="Maximum documents to return",
                        default=100,
                    ),
                ],
            ),
            ActionDefinition(
                name="aggregate",
                display_name="Aggregate",
                description="Run an aggregation pipeline",
                category="data",
                parameters=[
                    ActionParameter(
                        name="collection",
                        param_type=ActionParameterType.STRING,
                        description="Collection name",
                        required=True,
                    ),
                    ActionParameter(
                        name="pipeline",
                        param_type=ActionParameterType.ARRAY,
                        description="Aggregation pipeline stages",
                        required=True,
                    ),
                ],
            ),
        ])
        return actions

    async def connect(self) -> None:
        """Connect to MongoDB."""
        is_valid, errors = await self.validate_config()
        if not is_valid:
            raise ConfigurationError(
                f"Invalid configuration: {', '.join(errors)}",
            )

        try:
            # Placeholder for motor async client
            # from motor.motor_asyncio import AsyncIOMotorClient
            # self._client = AsyncIOMotorClient(connection_string)
            # self._database = self._client[self._instance.config["database"]]

            self._is_connected = True
            self.update_status(IntegrationStatus.ACTIVE)
        except Exception as e:
            raise ConnectionError(f"Failed to connect to MongoDB: {str(e)}")

    async def disconnect(self) -> None:
        """Disconnect from MongoDB."""
        if self._client:
            self._client.close()
            self._client = None
            self._database = None

        self._is_connected = False
        self.update_status(IntegrationStatus.INACTIVE)

    async def test_connection(self) -> tuple[bool, str]:
        """Test MongoDB connection."""
        try:
            # await self._client.admin.command("ping")
            return True, "Connection successful"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    async def execute_query(
        self,
        query: str,
        parameters: Optional[dict[str, Any]] = None,
    ) -> Any:
        """Execute a MongoDB query (find operation)."""
        # Parse query as JSON
        import json

        try:
            query_dict = json.loads(query) if isinstance(query, str) else query
        except json.JSONDecodeError:
            raise ActionExecutionError(
                "Invalid query format. Expected JSON.",
                code="INVALID_QUERY",
            )

        collection = query_dict.get("collection")
        if not collection:
            raise ActionExecutionError(
                "Collection name required",
                code="MISSING_COLLECTION",
            )

        # Placeholder
        return []

    async def list_resources(self) -> list[dict[str, Any]]:
        """List MongoDB collections."""
        if not self._database:
            return []

        # collections = await self._database.list_collection_names()
        # return [{"name": c, "type": "collection"} for c in collections]
        return []

    async def get_resource_schema(
        self,
        resource_name: str,
    ) -> dict[str, Any]:
        """Get collection schema by sampling documents."""
        # MongoDB is schema-less, so we sample documents
        return {
            "collection": resource_name,
            "type": "dynamic",
            "note": "MongoDB collections have dynamic schemas",
        }
