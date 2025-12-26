"""Base Custom Tool implementation.

Custom Tools are user-defined integrations based on OpenAPI specifications
or custom configurations. They allow connecting to any API or service.
"""

from datetime import datetime
from typing import Any, Optional, Type
from uuid import UUID

import httpx

from ...core.auth import AuthProvider, AuthProviderFactory
from ...core.base import (
    ActionExecutionError,
    AuthenticationError,
    BaseCustomTool,
    ConfigurationError,
    ConnectionError,
)
from ...core.models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
)


class CustomTool(BaseCustomTool):
    """Base implementation for Custom Tools.

    Custom Tools are dynamic integrations created from OpenAPI specs
    or manual configuration. They provide flexible HTTP-based integration.
    """

    DEFAULT_TIMEOUT: float = 30.0

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the custom tool.

        Args:
            instance: The configured instance
            catalog_entry: The catalog entry with action definitions
        """
        super().__init__(instance, catalog_entry)
        self._http_client: Optional[httpx.AsyncClient] = None
        self._auth_provider: Optional[AuthProvider] = None
        self._base_url: Optional[str] = None

    @classmethod
    def create_catalog_entry(cls) -> IntegrationCatalogEntry:
        """Create a basic catalog entry for custom tools."""
        from ...core.models import AuthenticationType

        return IntegrationCatalogEntry(
            integration_type=IntegrationType.CUSTOM_TOOL,
            metadata=IntegrationMetadata(
                name="custom_tool",
                display_name="Custom Tool",
                description="Custom API integration",
                version="1.0.0",
                supported_auth_types=[
                    AuthenticationType.NONE,
                    AuthenticationType.API_KEY,
                    AuthenticationType.BEARER_TOKEN,
                    AuthenticationType.BASIC_AUTH,
                    AuthenticationType.OAUTH2_CLIENT_CREDENTIALS,
                ],
            ),
            actions=[],
            config_schema={
                "type": "object",
                "required": ["base_url"],
                "properties": {
                    "base_url": {
                        "type": "string",
                        "description": "Base URL for the API",
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Request timeout in seconds",
                        "default": 30.0,
                    },
                    "headers": {
                        "type": "object",
                        "description": "Default headers to include",
                    },
                },
            },
        )

    @classmethod
    def from_openapi_spec(
        cls,
        spec: dict[str, Any],
        organization_id: UUID,
    ) -> tuple[IntegrationCatalogEntry, Type["CustomTool"]]:
        """Create a custom tool from an OpenAPI specification.

        Args:
            spec: The OpenAPI specification
            organization_id: The organization ID

        Returns:
            Tuple of (catalog entry, tool class)
        """
        from .openapi import OpenAPIParser

        # Parse OpenAPI spec to create catalog entry
        parser = OpenAPIParser(spec)
        catalog_entry = parser.to_catalog_entry()

        # Return the base CustomTool class (could create dynamic subclass)
        return catalog_entry, cls

    async def validate_config(self) -> tuple[bool, list[str]]:
        """Validate the instance configuration."""
        errors: list[str] = []
        config = self._instance.config

        if not config.get("base_url"):
            errors.append("base_url is required")

        return len(errors) == 0, errors

    async def connect(self) -> None:
        """Establish connection to the API."""
        is_valid, errors = await self.validate_config()
        if not is_valid:
            raise ConfigurationError(
                f"Invalid configuration: {', '.join(errors)}",
                code="INVALID_CONFIG",
            )

        self._base_url = self._instance.config.get("base_url")
        timeout = self._instance.config.get("timeout", self.DEFAULT_TIMEOUT)

        # Default headers
        default_headers = self._instance.config.get("headers", {})

        self._http_client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=timeout,
            headers=default_headers,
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
            health_endpoint = self._instance.config.get("health_endpoint", "/")
            response = await self._http_client.get(
                health_endpoint,
                headers=self._get_auth_headers(),
            )
            if response.status_code < 500:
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
        """Execute a custom tool action."""
        started_at = datetime.utcnow()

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

        try:
            if not self._is_connected:
                await self.connect()

            await self._ensure_auth()

            # Execute HTTP request based on action metadata
            result = await self._execute_http_action(action, request.parameters)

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
            )

    async def _execute_http_action(
        self,
        action: ActionDefinition,
        parameters: dict[str, Any],
    ) -> Any:
        """Execute an HTTP action.

        The action should have metadata containing:
        - method: HTTP method (GET, POST, etc.)
        - path: URL path template
        - path_params: Parameters to substitute in path
        - query_params: Parameters to send as query string
        - body_params: Parameters to send in request body
        """
        if not self._http_client:
            raise ActionExecutionError("Not connected", code="NOT_CONNECTED")

        # Get action metadata (stored in response_schema or tags)
        method = parameters.pop("_method", "GET").upper()
        path = parameters.pop("_path", "/")

        # Substitute path parameters
        for key, value in parameters.items():
            path = path.replace(f"{{{key}}}", str(value))

        # Separate query and body params
        query_params = parameters.pop("_query", {})
        body_params = parameters.pop("_body", parameters)

        # Build request
        headers = self._get_auth_headers()

        try:
            response = await self._http_client.request(
                method=method,
                url=path,
                params=query_params if query_params else None,
                json=body_params if method in ["POST", "PUT", "PATCH"] else None,
                headers=headers,
            )
            response.raise_for_status()

            # Parse response
            content_type = response.headers.get("content-type", "")
            if "application/json" in content_type:
                return response.json()
            else:
                return {"content": response.text, "status_code": response.status_code}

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

    async def execute_raw_request(
        self,
        method: str,
        path: str,
        query_params: Optional[dict[str, Any]] = None,
        body: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """Execute a raw HTTP request.

        Args:
            method: HTTP method
            path: URL path
            query_params: Query parameters
            body: Request body
            headers: Additional headers

        Returns:
            Response data
        """
        if not self._http_client:
            raise ActionExecutionError("Not connected", code="NOT_CONNECTED")

        await self._ensure_auth()

        all_headers = self._get_auth_headers()
        if headers:
            all_headers.update(headers)

        response = await self._http_client.request(
            method=method.upper(),
            url=path,
            params=query_params,
            json=body if method.upper() in ["POST", "PUT", "PATCH"] else None,
            headers=all_headers,
        )
        response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            return response.json()
        return {"content": response.text, "status_code": response.status_code}
