"""Base System Connector implementation.

System Connectors connect to predefined enterprise systems (QNXT, Salesforce, etc.)
with catalog-defined actions and authentication methods.
"""

from abc import abstractmethod
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

import httpx

from ...core.auth import AuthProvider, AuthProviderFactory
from ...core.base import (
    ActionExecutionError,
    AuthenticationError,
    BaseSystemConnector,
    ConfigurationError,
    ConnectionError,
)
from ...core.models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    AuthenticationConfig,
    AuthenticationType,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
)


class SystemConnector(BaseSystemConnector):
    """Base implementation for System Connectors.

    Provides common functionality for enterprise system integrations
    including HTTP client management, authentication, and action execution.
    """

    # Override in subclasses
    SYSTEM_NAME: str = "generic"
    SYSTEM_DISPLAY_NAME: str = "Generic System"
    SUPPORTED_VERSIONS: list[str] = ["1.0"]
    DEFAULT_TIMEOUT: float = 30.0

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the system connector.

        Args:
            instance: The configured instance
            catalog_entry: The catalog entry with action definitions
        """
        super().__init__(instance, catalog_entry)
        self._http_client: Optional[httpx.AsyncClient] = None
        self._auth_provider: Optional[AuthProvider] = None
        self._base_url: Optional[str] = None

    @classmethod
    def get_system_name(cls) -> str:
        """Get the system name."""
        return cls.SYSTEM_NAME

    @classmethod
    def get_supported_versions(cls) -> list[str]:
        """Get supported API versions."""
        return cls.SUPPORTED_VERSIONS

    @classmethod
    @abstractmethod
    def get_config_schema(cls) -> dict[str, Any]:
        """Get the JSON Schema for instance configuration.

        Returns:
            JSON Schema for configuration validation
        """
        pass

    @classmethod
    @abstractmethod
    def get_actions(cls) -> list[ActionDefinition]:
        """Get the action definitions for this system.

        Returns:
            List of action definitions
        """
        pass

    @classmethod
    def create_catalog_entry(cls) -> IntegrationCatalogEntry:
        """Create the catalog entry for this system connector."""
        return IntegrationCatalogEntry(
            integration_type=IntegrationType.SYSTEM_CONNECTOR,
            metadata=IntegrationMetadata(
                name=cls.SYSTEM_NAME,
                display_name=cls.SYSTEM_DISPLAY_NAME,
                description=f"System connector for {cls.SYSTEM_DISPLAY_NAME}",
                version=cls.SUPPORTED_VERSIONS[0] if cls.SUPPORTED_VERSIONS else "1.0.0",
                supported_auth_types=cls.get_supported_auth_types(),
            ),
            actions=cls.get_actions(),
            config_schema=cls.get_config_schema(),
        )

    @classmethod
    def get_supported_auth_types(cls) -> list[AuthenticationType]:
        """Get supported authentication types.

        Override in subclasses to specify supported auth methods.
        """
        return [
            AuthenticationType.API_KEY,
            AuthenticationType.BEARER_TOKEN,
            AuthenticationType.BASIC_AUTH,
            AuthenticationType.OAUTH2_CLIENT_CREDENTIALS,
        ]

    async def validate_config(self) -> tuple[bool, list[str]]:
        """Validate the instance configuration."""
        errors: list[str] = []
        config = self._instance.config

        # Validate required base_url
        if not config.get("base_url"):
            errors.append("base_url is required")

        # Validate against config schema
        schema = self.get_config_schema()
        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in config or config[field] is None:
                errors.append(f"{field} is required")

        return len(errors) == 0, errors

    async def connect(self) -> None:
        """Establish connection to the system."""
        # Validate configuration
        is_valid, errors = await self.validate_config()
        if not is_valid:
            raise ConfigurationError(
                f"Invalid configuration: {', '.join(errors)}",
                code="INVALID_CONFIG",
                details={"errors": errors},
            )

        # Get base URL
        self._base_url = self._instance.config.get("base_url")

        # Create HTTP client
        timeout = self._instance.config.get("timeout", self.DEFAULT_TIMEOUT)
        self._http_client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
        )

        # Setup authentication
        if self._instance.auth_config:
            self._auth_provider = AuthProviderFactory.create(
                self._instance.auth_config,
                **self._instance.config.get("auth_options", {}),
            )
            try:
                await self._auth_provider.authenticate()
            except Exception as e:
                await self.disconnect()
                raise AuthenticationError(
                    f"Authentication failed: {str(e)}",
                    code="AUTH_FAILED",
                )

        self._is_connected = True
        self.update_status(IntegrationStatus.ACTIVE)

    async def disconnect(self) -> None:
        """Disconnect and clean up resources."""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None

        if self._auth_provider:
            await self._auth_provider.revoke()
            self._auth_provider = None

        self._is_connected = False
        self.update_status(IntegrationStatus.INACTIVE)

    async def health_check(self) -> tuple[bool, str]:
        """Check health of the connection."""
        if not self._is_connected or not self._http_client:
            return False, "Not connected"

        try:
            # Try to hit a health endpoint if configured
            health_endpoint = self._instance.config.get("health_endpoint", "/health")
            response = await self._http_client.get(
                health_endpoint,
                headers=self._get_auth_headers(),
            )
            if response.status_code == 200:
                return True, "Healthy"
            return False, f"Health check returned {response.status_code}"
        except Exception as e:
            return False, f"Health check failed: {str(e)}"

    def _get_auth_headers(self) -> dict[str, str]:
        """Get authentication headers."""
        if self._auth_provider:
            return self._auth_provider.get_auth_headers()
        return {}

    async def _ensure_auth(self) -> None:
        """Ensure authentication is valid."""
        if self._auth_provider:
            await self._auth_provider.ensure_authenticated()

    async def execute_action(
        self,
        request: ActionExecutionRequest,
    ) -> ActionExecutionResult:
        """Execute an action on the system."""
        started_at = datetime.utcnow()

        # Validate action exists and is enabled
        action = self.get_action(request.action_id)
        if not action:
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=False,
                error_code="ACTION_NOT_FOUND",
                error_message=f"Action {request.action_id} not found",
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        if not self.is_action_enabled(request.action_id):
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=False,
                error_code="ACTION_DISABLED",
                error_message=f"Action {action.name} is disabled",
                started_at=started_at,
                completed_at=datetime.utcnow(),
            )

        try:
            # Ensure connected
            if not self._is_connected:
                await self.connect()

            # Ensure auth is valid
            await self._ensure_auth()

            # Execute the action
            result_data = await self._execute_action_impl(action, request.parameters)

            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)

            # Update last used timestamp
            self._instance.last_used_at = completed_at

            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=True,
                data=result_data,
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=duration_ms,
            )

        except ActionExecutionError as e:
            completed_at = datetime.utcnow()
            return ActionExecutionResult(
                action_id=request.action_id,
                instance_id=request.instance_id,
                success=False,
                error_code=e.code,
                error_message=e.message,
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
    async def _execute_action_impl(
        self,
        action: ActionDefinition,
        parameters: dict[str, Any],
    ) -> Any:
        """Implementation-specific action execution.

        Args:
            action: The action definition
            parameters: The action parameters

        Returns:
            The action result data

        Raises:
            ActionExecutionError: If execution fails
        """
        pass

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict[str, Any]] = None,
        json_data: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> httpx.Response:
        """Make an HTTP request to the system.

        Args:
            method: HTTP method
            endpoint: API endpoint
            params: Query parameters
            json_data: JSON request body
            headers: Additional headers

        Returns:
            HTTP response

        Raises:
            ActionExecutionError: If request fails
        """
        if not self._http_client:
            raise ActionExecutionError(
                "Not connected",
                code="NOT_CONNECTED",
            )

        all_headers = self._get_auth_headers()
        if headers:
            all_headers.update(headers)

        try:
            response = await self._http_client.request(
                method=method,
                url=endpoint,
                params=params,
                json=json_data,
                headers=all_headers,
            )
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            raise ActionExecutionError(
                f"HTTP error: {e.response.status_code}",
                code="HTTP_ERROR",
                details={
                    "status_code": e.response.status_code,
                    "response_body": e.response.text,
                },
            )
        except httpx.RequestError as e:
            raise ActionExecutionError(
                f"Request error: {str(e)}",
                code="REQUEST_ERROR",
            )
