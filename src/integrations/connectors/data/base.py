"""Base Data Connector implementation.

Data Connectors provide access to databases and storage systems
with standardized query and data retrieval interfaces.
"""

from abc import abstractmethod
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from ...core.base import (
    ActionExecutionError,
    BaseDataConnector,
    ConfigurationError,
    ConnectionError,
)
from ...core.models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    ActionParameter,
    ActionParameterType,
    DataConnectorType,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
)


class DataConnector(BaseDataConnector):
    """Base implementation for Data Connectors.

    Provides common functionality for database and storage integrations
    including connection management and query execution.
    """

    # Override in subclasses
    CONNECTOR_TYPE: DataConnectorType = DataConnectorType.CUSTOM
    CONNECTOR_DISPLAY_NAME: str = "Data Connector"

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the data connector.

        Args:
            instance: The configured instance
            catalog_entry: The catalog entry
        """
        super().__init__(instance, catalog_entry)
        self._connection: Any = None

    @classmethod
    def get_connector_type(cls) -> DataConnectorType:
        """Get the connector type."""
        return cls.CONNECTOR_TYPE

    @classmethod
    @abstractmethod
    def get_config_schema(cls) -> dict[str, Any]:
        """Get the JSON Schema for instance configuration."""
        pass

    @classmethod
    def get_base_actions(cls) -> list[ActionDefinition]:
        """Get the base actions available for all data connectors."""
        return [
            ActionDefinition(
                name="execute_query",
                display_name="Execute Query",
                description="Execute a query on the data source",
                category="data",
                parameters=[
                    ActionParameter(
                        name="query",
                        param_type=ActionParameterType.STRING,
                        description="The query to execute",
                        required=True,
                    ),
                    ActionParameter(
                        name="parameters",
                        param_type=ActionParameterType.OBJECT,
                        description="Query parameters for parameterized queries",
                        required=False,
                    ),
                    ActionParameter(
                        name="limit",
                        param_type=ActionParameterType.INTEGER,
                        description="Maximum number of results to return",
                        required=False,
                        default=1000,
                    ),
                ],
            ),
            ActionDefinition(
                name="list_resources",
                display_name="List Resources",
                description="List available resources (tables, buckets, etc.)",
                category="discovery",
                parameters=[
                    ActionParameter(
                        name="filter",
                        param_type=ActionParameterType.STRING,
                        description="Optional filter pattern",
                        required=False,
                    ),
                ],
            ),
            ActionDefinition(
                name="get_schema",
                display_name="Get Schema",
                description="Get the schema of a resource",
                category="discovery",
                parameters=[
                    ActionParameter(
                        name="resource_name",
                        param_type=ActionParameterType.STRING,
                        description="Name of the resource",
                        required=True,
                    ),
                ],
            ),
            ActionDefinition(
                name="test_connection",
                display_name="Test Connection",
                description="Test the connection to the data source",
                category="system",
                parameters=[],
            ),
        ]

    @classmethod
    def create_catalog_entry(cls) -> IntegrationCatalogEntry:
        """Create the catalog entry for this data connector."""
        return IntegrationCatalogEntry(
            integration_type=IntegrationType.DATA_CONNECTOR,
            metadata=IntegrationMetadata(
                name=cls.CONNECTOR_TYPE.value,
                display_name=cls.CONNECTOR_DISPLAY_NAME,
                description=f"Data connector for {cls.CONNECTOR_DISPLAY_NAME}",
                version="1.0.0",
                supported_auth_types=cls.get_supported_auth_types(),
            ),
            actions=cls.get_base_actions(),
            config_schema=cls.get_config_schema(),
        )

    @classmethod
    def get_supported_auth_types(cls) -> list:
        """Get supported authentication types."""
        from ...core.models import AuthenticationType

        return [
            AuthenticationType.BASIC_AUTH,
            AuthenticationType.API_KEY,
        ]

    async def validate_config(self) -> tuple[bool, list[str]]:
        """Validate the instance configuration."""
        errors: list[str] = []
        config = self._instance.config

        # Validate against config schema
        schema = self.get_config_schema()
        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in config or config[field] is None:
                errors.append(f"{field} is required")

        return len(errors) == 0, errors

    async def health_check(self) -> tuple[bool, str]:
        """Check health of the connection."""
        if not self._is_connected:
            return False, "Not connected"

        try:
            success, message = await self.test_connection()
            return success, message
        except Exception as e:
            return False, f"Health check failed: {str(e)}"

    async def execute_action(
        self,
        request: ActionExecutionRequest,
    ) -> ActionExecutionResult:
        """Execute an action on the data source."""
        started_at = datetime.utcnow()
        action = self.get_action(request.action_id)

        if not action:
            action = self.get_action_by_name(request.parameters.get("action_name", ""))

        if not action:
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=False,
                error_code="ACTION_NOT_FOUND",
                error_message="Action not found",
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        try:
            if not self._is_connected:
                await self.connect()

            # Route to appropriate handler
            if action.name == "execute_query":
                result = await self.execute_query(
                    query=request.parameters.get("query", ""),
                    parameters=request.parameters.get("parameters"),
                )
            elif action.name == "list_resources":
                result = await self.list_resources()
            elif action.name == "get_schema":
                result = await self.get_resource_schema(
                    request.parameters.get("resource_name", "")
                )
            elif action.name == "test_connection":
                success, message = await self.test_connection()
                result = {"success": success, "message": message}
            else:
                result = await self._execute_custom_action(action, request.parameters)

            completed_at = datetime.utcnow()
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=True,
                data=result,
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=int((completed_at - started_at).total_seconds() * 1000),
            )

        except Exception as e:
            completed_at = datetime.utcnow()
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=False,
                error_code="EXECUTION_ERROR",
                error_message=str(e),
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=int((completed_at - started_at).total_seconds() * 1000),
            )

    @abstractmethod
    async def get_resource_schema(
        self,
        resource_name: str,
    ) -> dict[str, Any]:
        """Get the schema of a resource.

        Args:
            resource_name: Name of the resource

        Returns:
            Schema information
        """
        pass

    async def _execute_custom_action(
        self,
        action: ActionDefinition,
        parameters: dict[str, Any],
    ) -> Any:
        """Execute a custom action.

        Override in subclasses to add custom actions.
        """
        raise ActionExecutionError(
            f"Unknown action: {action.name}",
            code="UNKNOWN_ACTION",
        )
