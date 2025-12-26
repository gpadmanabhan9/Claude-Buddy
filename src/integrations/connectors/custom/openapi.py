"""OpenAPI specification parser.

This module provides parsing of OpenAPI 3.x specifications to create
dynamic Custom Tool integrations.
"""

import re
from typing import Any, Optional
from uuid import uuid4

from ...core.models import (
    ActionDefinition,
    ActionParameter,
    ActionParameterType,
    AuthenticationType,
    IntegrationCatalogEntry,
    IntegrationMetadata,
    IntegrationType,
)


class OpenAPIParseError(Exception):
    """Error parsing OpenAPI specification."""

    pass


class OpenAPIParser:
    """Parser for OpenAPI 3.x specifications.

    Converts OpenAPI specs into integration catalog entries with
    actions corresponding to API operations.
    """

    # Mapping of OpenAPI types to ActionParameterType
    TYPE_MAPPING = {
        "string": ActionParameterType.STRING,
        "integer": ActionParameterType.INTEGER,
        "number": ActionParameterType.NUMBER,
        "boolean": ActionParameterType.BOOLEAN,
        "array": ActionParameterType.ARRAY,
        "object": ActionParameterType.OBJECT,
    }

    # Mapping of OpenAPI security schemes to AuthenticationType
    AUTH_MAPPING = {
        "apiKey": AuthenticationType.API_KEY,
        "http": {
            "basic": AuthenticationType.BASIC_AUTH,
            "bearer": AuthenticationType.BEARER_TOKEN,
        },
        "oauth2": {
            "clientCredentials": AuthenticationType.OAUTH2_CLIENT_CREDENTIALS,
            "authorizationCode": AuthenticationType.OAUTH2_AUTHORIZATION_CODE,
        },
    }

    def __init__(self, spec: dict[str, Any]):
        """Initialize the parser.

        Args:
            spec: The OpenAPI specification dictionary

        Raises:
            OpenAPIParseError: If spec is invalid
        """
        self._spec = spec
        self._validate_spec()

    def _validate_spec(self) -> None:
        """Validate the OpenAPI specification."""
        if not isinstance(self._spec, dict):
            raise OpenAPIParseError("Specification must be a dictionary")

        # Check for OpenAPI version
        openapi_version = self._spec.get("openapi", "")
        if not openapi_version.startswith("3."):
            raise OpenAPIParseError(
                f"Only OpenAPI 3.x is supported, got: {openapi_version}"
            )

        # Check required fields
        if "info" not in self._spec:
            raise OpenAPIParseError("Missing required 'info' field")

        if "paths" not in self._spec:
            raise OpenAPIParseError("Missing required 'paths' field")

    def to_catalog_entry(self) -> IntegrationCatalogEntry:
        """Convert the OpenAPI spec to an integration catalog entry.

        Returns:
            The catalog entry for this API
        """
        info = self._spec.get("info", {})
        servers = self._spec.get("servers", [])

        # Extract metadata
        metadata = IntegrationMetadata(
            name=self._to_snake_case(info.get("title", "custom_api")),
            display_name=info.get("title", "Custom API"),
            description=info.get("description", ""),
            version=info.get("version", "1.0.0"),
            documentation_url=info.get("termsOfService"),
            supported_auth_types=self._parse_security_schemes(),
            tags=self._extract_tags(),
        )

        # Parse operations into actions
        actions = self._parse_operations()

        # Build config schema
        config_schema = self._build_config_schema(servers)

        return IntegrationCatalogEntry(
            integration_type=IntegrationType.CUSTOM_TOOL,
            metadata=metadata,
            actions=actions,
            config_schema=config_schema,
        )

    def _to_snake_case(self, text: str) -> str:
        """Convert text to snake_case."""
        # Replace spaces and special chars with underscores
        text = re.sub(r"[^a-zA-Z0-9]", "_", text)
        # Convert camelCase to snake_case
        text = re.sub(r"([a-z])([A-Z])", r"\1_\2", text)
        # Remove consecutive underscores and lowercase
        text = re.sub(r"_+", "_", text).lower()
        return text.strip("_")

    def _parse_security_schemes(self) -> list[AuthenticationType]:
        """Parse security schemes from the spec."""
        auth_types: list[AuthenticationType] = []
        components = self._spec.get("components", {})
        security_schemes = components.get("securitySchemes", {})

        for scheme_name, scheme in security_schemes.items():
            scheme_type = scheme.get("type")

            if scheme_type == "apiKey":
                auth_types.append(AuthenticationType.API_KEY)

            elif scheme_type == "http":
                http_scheme = scheme.get("scheme", "").lower()
                if http_scheme == "basic":
                    auth_types.append(AuthenticationType.BASIC_AUTH)
                elif http_scheme == "bearer":
                    auth_types.append(AuthenticationType.BEARER_TOKEN)

            elif scheme_type == "oauth2":
                flows = scheme.get("flows", {})
                if "clientCredentials" in flows:
                    auth_types.append(AuthenticationType.OAUTH2_CLIENT_CREDENTIALS)
                if "authorizationCode" in flows:
                    auth_types.append(AuthenticationType.OAUTH2_AUTHORIZATION_CODE)

        # Default to no auth if none specified
        if not auth_types:
            auth_types.append(AuthenticationType.NONE)

        return list(set(auth_types))

    def _extract_tags(self) -> list[str]:
        """Extract tags from the spec."""
        tags = self._spec.get("tags", [])
        return [tag.get("name", "") for tag in tags if tag.get("name")]

    def _parse_operations(self) -> list[ActionDefinition]:
        """Parse API operations into actions."""
        actions: list[ActionDefinition] = []
        paths = self._spec.get("paths", {})

        for path, path_item in paths.items():
            # Handle path-level parameters
            path_params = path_item.get("parameters", [])

            for method in ["get", "post", "put", "patch", "delete", "head", "options"]:
                if method not in path_item:
                    continue

                operation = path_item[method]
                action = self._parse_operation(path, method, operation, path_params)
                if action:
                    actions.append(action)

        return actions

    def _parse_operation(
        self,
        path: str,
        method: str,
        operation: dict[str, Any],
        path_params: list[dict[str, Any]],
    ) -> Optional[ActionDefinition]:
        """Parse a single operation into an action."""
        operation_id = operation.get("operationId")
        if not operation_id:
            # Generate operation ID from method and path
            operation_id = f"{method}_{self._to_snake_case(path)}"

        # Combine path-level and operation-level parameters
        all_params = path_params + operation.get("parameters", [])

        # Parse parameters
        parameters = []
        for param in all_params:
            parsed = self._parse_parameter(param)
            if parsed:
                parameters.append(parsed)

        # Parse request body
        request_body = operation.get("requestBody", {})
        if request_body:
            body_params = self._parse_request_body(request_body)
            parameters.extend(body_params)

        # Add metadata parameters for execution
        parameters.extend([
            ActionParameter(
                name="_method",
                param_type=ActionParameterType.STRING,
                description="HTTP method",
                required=False,
                default=method.upper(),
            ),
            ActionParameter(
                name="_path",
                param_type=ActionParameterType.STRING,
                description="URL path",
                required=False,
                default=path,
            ),
        ])

        # Parse response schema
        response_schema = self._parse_responses(operation.get("responses", {}))

        # Determine category from tags
        tags = operation.get("tags", [])
        category = tags[0] if tags else "default"

        return ActionDefinition(
            id=uuid4(),
            name=operation_id,
            display_name=operation.get("summary", operation_id),
            description=operation.get("description", ""),
            category=category,
            parameters=parameters,
            response_schema=response_schema,
            tags=tags,
        )

    def _parse_parameter(
        self,
        param: dict[str, Any],
    ) -> Optional[ActionParameter]:
        """Parse an OpenAPI parameter into an ActionParameter."""
        name = param.get("name")
        if not name:
            return None

        schema = param.get("schema", {})
        param_type = self._map_type(schema.get("type", "string"))

        return ActionParameter(
            name=name,
            param_type=param_type,
            description=param.get("description", ""),
            required=param.get("required", False),
            default=schema.get("default"),
            enum_values=schema.get("enum"),
        )

    def _parse_request_body(
        self,
        request_body: dict[str, Any],
    ) -> list[ActionParameter]:
        """Parse request body into parameters."""
        parameters: list[ActionParameter] = []

        content = request_body.get("content", {})
        json_content = content.get("application/json", {})
        schema = json_content.get("schema", {})

        if schema.get("type") == "object":
            properties = schema.get("properties", {})
            required_props = schema.get("required", [])

            for prop_name, prop_schema in properties.items():
                param_type = self._map_type(prop_schema.get("type", "string"))
                parameters.append(
                    ActionParameter(
                        name=prop_name,
                        param_type=param_type,
                        description=prop_schema.get("description", ""),
                        required=prop_name in required_props,
                        default=prop_schema.get("default"),
                        enum_values=prop_schema.get("enum"),
                    )
                )

        return parameters

    def _parse_responses(
        self,
        responses: dict[str, Any],
    ) -> Optional[dict[str, Any]]:
        """Parse response schemas."""
        # Look for successful response (2xx)
        for status_code in ["200", "201", "202", "204"]:
            if status_code in responses:
                response = responses[status_code]
                content = response.get("content", {})
                json_content = content.get("application/json", {})
                return json_content.get("schema")

        return None

    def _map_type(self, openapi_type: str) -> ActionParameterType:
        """Map OpenAPI type to ActionParameterType."""
        return self.TYPE_MAPPING.get(openapi_type, ActionParameterType.STRING)

    def _build_config_schema(
        self,
        servers: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build configuration schema from servers."""
        # Extract server URLs
        server_urls = [s.get("url", "") for s in servers if s.get("url")]

        schema = {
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
                    "additionalProperties": {"type": "string"},
                },
            },
        }

        # Add server URL options if available
        if server_urls:
            schema["properties"]["base_url"]["enum"] = server_urls
            schema["properties"]["base_url"]["default"] = server_urls[0]

        return schema


def parse_openapi_spec(spec: dict[str, Any]) -> IntegrationCatalogEntry:
    """Parse an OpenAPI specification into a catalog entry.

    Args:
        spec: The OpenAPI specification

    Returns:
        The catalog entry

    Raises:
        OpenAPIParseError: If parsing fails
    """
    parser = OpenAPIParser(spec)
    return parser.to_catalog_entry()


def load_openapi_from_url(url: str) -> dict[str, Any]:
    """Load an OpenAPI specification from a URL.

    Args:
        url: URL to the OpenAPI spec (JSON or YAML)

    Returns:
        The parsed specification

    Raises:
        OpenAPIParseError: If loading or parsing fails
    """
    import httpx

    try:
        response = httpx.get(url, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise OpenAPIParseError(f"Failed to fetch spec from URL: {str(e)}")

    content_type = response.headers.get("content-type", "")

    if "yaml" in content_type or url.endswith((".yaml", ".yml")):
        try:
            import yaml

            return yaml.safe_load(response.text)
        except ImportError:
            raise OpenAPIParseError("PyYAML required for YAML specs: pip install pyyaml")
        except yaml.YAMLError as e:
            raise OpenAPIParseError(f"Failed to parse YAML: {str(e)}")
    else:
        try:
            return response.json()
        except Exception as e:
            raise OpenAPIParseError(f"Failed to parse JSON: {str(e)}")
