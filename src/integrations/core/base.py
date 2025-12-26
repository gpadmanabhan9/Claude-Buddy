"""Base integration interface.

This module defines the abstract base classes that all integration types must implement.
It provides a standard interface for configuring, authenticating, and executing actions.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, Type
from uuid import UUID

from .models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    AuthenticationConfig,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
)


class IntegrationError(Exception):
    """Base exception for integration errors."""

    def __init__(
        self,
        message: str,
        code: str = "INTEGRATION_ERROR",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class AuthenticationError(IntegrationError):
    """Authentication-related errors."""

    def __init__(
        self,
        message: str,
        code: str = "AUTH_ERROR",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message, code, details)


class ConfigurationError(IntegrationError):
    """Configuration-related errors."""

    def __init__(
        self,
        message: str,
        code: str = "CONFIG_ERROR",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message, code, details)


class ActionExecutionError(IntegrationError):
    """Action execution errors."""

    def __init__(
        self,
        message: str,
        code: str = "EXECUTION_ERROR",
        details: Optional[dict[str, Any]] = None,
        action_id: Optional[UUID] = None,
    ):
        super().__init__(message, code, details)
        self.action_id = action_id


class ConnectionError(IntegrationError):
    """Connection-related errors."""

    def __init__(
        self,
        message: str,
        code: str = "CONNECTION_ERROR",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(message, code, details)


class BaseIntegration(ABC):
    """Abstract base class for all integrations.

    This class defines the standard interface that all integration types
    (System Connectors, Data Connectors, Custom Tools, MCP Servers) must implement.

    Lifecycle:
    1. create() - Static factory method to create integration spec
    2. __init__() - Initialize with instance configuration
    3. validate_config() - Validate the configuration
    4. connect() - Establish connection
    5. execute_action() - Execute actions
    6. disconnect() - Clean up resources
    """

    # Class-level attributes to be overridden by subclasses
    integration_type: IntegrationType
    metadata: IntegrationMetadata

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the integration with instance configuration.

        Args:
            instance: The configured instance with credentials and settings
            catalog_entry: The catalog entry defining available actions
        """
        self._instance = instance
        self._catalog_entry = catalog_entry
        self._is_connected = False
        self._actions: dict[UUID, ActionDefinition] = {
            action.id: action for action in catalog_entry.actions
        }

    @property
    def instance(self) -> IntegrationInstance:
        """Get the integration instance."""
        return self._instance

    @property
    def catalog_entry(self) -> IntegrationCatalogEntry:
        """Get the catalog entry."""
        return self._catalog_entry

    @property
    def is_connected(self) -> bool:
        """Check if the integration is connected."""
        return self._is_connected

    @property
    def organization_id(self) -> UUID:
        """Get the organization ID."""
        return self._instance.organization_id

    @classmethod
    @abstractmethod
    def create_catalog_entry(cls) -> IntegrationCatalogEntry:
        """Create the catalog entry for this integration type.

        This is a factory method that creates the integration specification
        including metadata, available actions, and configuration schema.

        Returns:
            The catalog entry for this integration type.
        """
        pass

    @abstractmethod
    async def validate_config(self) -> tuple[bool, list[str]]:
        """Validate the instance configuration.

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        pass

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the external system.

        Raises:
            ConnectionError: If connection fails
            AuthenticationError: If authentication fails
        """
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect and clean up resources."""
        pass

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Check the health of the integration connection.

        Returns:
            Tuple of (is_healthy, status message)
        """
        pass

    @abstractmethod
    async def execute_action(
        self,
        request: ActionExecutionRequest,
    ) -> ActionExecutionResult:
        """Execute an action on the external system.

        Args:
            request: The action execution request

        Returns:
            The result of the action execution

        Raises:
            ActionExecutionError: If execution fails
        """
        pass

    def get_action(self, action_id: UUID) -> Optional[ActionDefinition]:
        """Get an action definition by ID.

        Args:
            action_id: The action ID

        Returns:
            The action definition or None if not found
        """
        return self._actions.get(action_id)

    def get_action_by_name(self, name: str) -> Optional[ActionDefinition]:
        """Get an action definition by name.

        Args:
            name: The action name

        Returns:
            The action definition or None if not found
        """
        for action in self._actions.values():
            if action.name == name:
                return action
        return None

    def list_actions(self) -> list[ActionDefinition]:
        """List all available actions.

        Returns:
            List of action definitions
        """
        return list(self._actions.values())

    def is_action_enabled(self, action_id: UUID) -> bool:
        """Check if an action is enabled for this instance.

        Args:
            action_id: The action ID

        Returns:
            True if enabled, False otherwise
        """
        # Empty list means all actions are enabled
        if not self._instance.enabled_actions:
            return action_id in self._actions
        return action_id in self._instance.enabled_actions

    async def refresh_credentials(self) -> bool:
        """Refresh authentication credentials if needed.

        Returns:
            True if credentials were refreshed, False if not needed
        """
        # Default implementation - subclasses can override
        return False

    def update_status(self, status: IntegrationStatus, error_message: Optional[str] = None) -> None:
        """Update the instance status.

        Args:
            status: The new status
            error_message: Optional error message
        """
        self._instance.status = status
        self._instance.error_message = error_message

    async def __aenter__(self) -> "BaseIntegration":
        """Context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        await self.disconnect()


class BaseSystemConnector(BaseIntegration):
    """Base class for System Connectors.

    System Connectors connect to predefined systems (QNXT, Salesforce, etc.)
    with catalog-defined actions and authentication methods.
    """

    integration_type = IntegrationType.SYSTEM_CONNECTOR

    @classmethod
    @abstractmethod
    def get_system_name(cls) -> str:
        """Get the system name (e.g., 'qnxt', 'salesforce')."""
        pass

    @classmethod
    @abstractmethod
    def get_supported_versions(cls) -> list[str]:
        """Get list of supported API versions."""
        pass


class BaseDataConnector(BaseIntegration):
    """Base class for Data Connectors.

    Data Connectors provide access to databases and storage systems.
    """

    integration_type = IntegrationType.DATA_CONNECTOR

    @abstractmethod
    async def test_connection(self) -> tuple[bool, str]:
        """Test the database/storage connection.

        Returns:
            Tuple of (success, message)
        """
        pass

    @abstractmethod
    async def execute_query(
        self,
        query: str,
        parameters: Optional[dict[str, Any]] = None,
    ) -> Any:
        """Execute a query on the data source.

        Args:
            query: The query to execute
            parameters: Query parameters

        Returns:
            Query results
        """
        pass

    @abstractmethod
    async def list_resources(self) -> list[dict[str, Any]]:
        """List available resources (tables, buckets, etc.).

        Returns:
            List of resource metadata
        """
        pass


class BaseCustomTool(BaseIntegration):
    """Base class for Custom Tools.

    Custom Tools are defined by OpenAPI specifications or custom configurations.
    """

    integration_type = IntegrationType.CUSTOM_TOOL

    @classmethod
    @abstractmethod
    def from_openapi_spec(
        cls,
        spec: dict[str, Any],
        organization_id: UUID,
    ) -> tuple[IntegrationCatalogEntry, Type["BaseCustomTool"]]:
        """Create a custom tool from an OpenAPI specification.

        Args:
            spec: The OpenAPI specification
            organization_id: The organization ID

        Returns:
            Tuple of (catalog entry, tool class)
        """
        pass


class BaseMCPServer(BaseIntegration):
    """Base class for MCP (Model Context Protocol) Servers.

    MCP Servers provide a standardized way to connect to external tools
    and resources through the Model Context Protocol.
    """

    integration_type = IntegrationType.MCP_SERVER

    @abstractmethod
    async def list_tools(self) -> list[dict[str, Any]]:
        """List available MCP tools.

        Returns:
            List of tool definitions
        """
        pass

    @abstractmethod
    async def list_resources(self) -> list[dict[str, Any]]:
        """List available MCP resources.

        Returns:
            List of resource definitions
        """
        pass

    @abstractmethod
    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """Call an MCP tool.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        pass

    @abstractmethod
    async def read_resource(
        self,
        resource_uri: str,
    ) -> Any:
        """Read an MCP resource.

        Args:
            resource_uri: URI of the resource to read

        Returns:
            Resource content
        """
        pass
