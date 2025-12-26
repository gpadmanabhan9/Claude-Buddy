"""Core models for the standard integration interface.

This module defines the foundational data models used across all integration types
including System Connectors, Data Connectors, Custom Tools, and MCP Servers.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, ConfigDict


class IntegrationType(str, Enum):
    """Types of integrations supported by the platform."""

    SYSTEM_CONNECTOR = "system_connector"
    DATA_CONNECTOR = "data_connector"
    CUSTOM_TOOL = "custom_tool"
    MCP_SERVER = "mcp_server"


class IntegrationStatus(str, Enum):
    """Status of an integration instance."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    CONFIGURING = "configuring"
    PENDING_AUTH = "pending_auth"


class AuthenticationType(str, Enum):
    """Supported authentication methods."""

    NONE = "none"
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    BASIC_AUTH = "basic_auth"
    OAUTH2_CLIENT_CREDENTIALS = "oauth2_client_credentials"
    OAUTH2_AUTHORIZATION_CODE = "oauth2_authorization_code"
    OAUTH2_PKCE = "oauth2_pkce"
    MTLS = "mtls"
    CUSTOM = "custom"


class DataConnectorType(str, Enum):
    """Types of data connectors."""

    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MSSQL = "mssql"
    ORACLE = "oracle"
    MONGODB = "mongodb"
    REDIS = "redis"
    ELASTICSEARCH = "elasticsearch"
    S3 = "s3"
    AZURE_BLOB = "azure_blob"
    GCS = "gcs"
    SFTP = "sftp"
    CUSTOM = "custom"


class ActionParameterType(str, Enum):
    """Types of parameters for actions."""

    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"
    DATE = "date"
    DATETIME = "datetime"
    FILE = "file"
    SECRET = "secret"


class TouchpointType(str, Enum):
    """Platform touchpoints where integrations can be used."""

    AGENT = "agent"
    WORKFLOW = "workflow"
    KNOWLEDGE_HUB = "knowledge_hub"
    API = "api"
    SCHEDULED_JOB = "scheduled_job"


# Base Configuration Models

class AuthenticationConfig(BaseModel):
    """Configuration for authentication credentials."""

    model_config = ConfigDict(populate_by_name=True)

    auth_type: AuthenticationType = Field(
        ...,
        description="The type of authentication"
    )
    credentials: dict[str, Any] = Field(
        default_factory=dict,
        description="Encrypted credential values (keys depend on auth_type)"
    )
    token_url: Optional[str] = Field(
        None,
        description="OAuth2 token endpoint URL"
    )
    authorization_url: Optional[str] = Field(
        None,
        description="OAuth2 authorization endpoint URL"
    )
    scopes: list[str] = Field(
        default_factory=list,
        description="OAuth2 scopes required"
    )
    expires_at: Optional[datetime] = Field(
        None,
        description="Token expiration timestamp"
    )
    refresh_token: Optional[str] = Field(
        None,
        description="OAuth2 refresh token (encrypted)"
    )


class ActionParameter(BaseModel):
    """Definition of a parameter for an action."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., description="Parameter name")
    param_type: ActionParameterType = Field(
        ...,
        alias="type",
        description="Parameter data type"
    )
    description: str = Field("", description="Parameter description")
    required: bool = Field(False, description="Whether parameter is required")
    default: Optional[Any] = Field(None, description="Default value")
    enum_values: Optional[list[Any]] = Field(
        None,
        alias="enum",
        description="Allowed enum values"
    )
    min_value: Optional[float] = Field(None, description="Minimum value for numbers")
    max_value: Optional[float] = Field(None, description="Maximum value for numbers")
    pattern: Optional[str] = Field(None, description="Regex pattern for strings")
    items_type: Optional[ActionParameterType] = Field(
        None,
        description="Type of array items"
    )
    properties: Optional[dict[str, "ActionParameter"]] = Field(
        None,
        description="Properties for object type"
    )


class ActionDefinition(BaseModel):
    """Definition of an action/tool that can be executed."""

    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Unique action ID")
    name: str = Field(..., description="Action name (machine-readable)")
    display_name: str = Field(..., description="Human-readable action name")
    description: str = Field(..., description="Action description")
    category: str = Field("default", description="Action category for grouping")
    parameters: list[ActionParameter] = Field(
        default_factory=list,
        description="Input parameters"
    )
    response_schema: Optional[dict[str, Any]] = Field(
        None,
        description="JSON Schema for response"
    )
    is_async: bool = Field(False, description="Whether action runs asynchronously")
    timeout_seconds: int = Field(30, description="Action timeout in seconds")
    rate_limit: Optional[int] = Field(
        None,
        description="Max calls per minute"
    )
    requires_confirmation: bool = Field(
        False,
        description="Whether action requires user confirmation"
    )
    tags: list[str] = Field(default_factory=list, description="Tags for filtering")


class IntegrationMetadata(BaseModel):
    """Metadata for an integration definition."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., description="Integration name (machine-readable)")
    display_name: str = Field(..., description="Human-readable name")
    description: str = Field(..., description="Integration description")
    version: str = Field("1.0.0", description="Version of the integration spec")
    vendor: Optional[str] = Field(None, description="Vendor/provider name")
    documentation_url: Optional[str] = Field(None, description="Link to docs")
    icon_url: Optional[str] = Field(None, description="Icon URL")
    tags: list[str] = Field(default_factory=list, description="Tags for filtering")
    supported_auth_types: list[AuthenticationType] = Field(
        default_factory=list,
        description="Authentication methods supported"
    )


class IntegrationCatalogEntry(BaseModel):
    """Entry in the integration catalog (template/spec)."""

    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Catalog entry ID")
    integration_type: IntegrationType = Field(..., description="Type of integration")
    metadata: IntegrationMetadata = Field(..., description="Integration metadata")
    actions: list[ActionDefinition] = Field(
        default_factory=list,
        description="Available actions"
    )
    config_schema: dict[str, Any] = Field(
        default_factory=dict,
        description="JSON Schema for configuration"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    is_public: bool = Field(True, description="Whether visible in public catalog")


class IntegrationInstance(BaseModel):
    """An instance of an integration configured for an organization."""

    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Instance ID")
    catalog_entry_id: UUID = Field(..., description="Reference to catalog entry")
    organization_id: UUID = Field(..., description="Owning organization ID")
    name: str = Field(..., description="Instance name (e.g., 'QNXT Sandbox')")
    description: str = Field("", description="Instance description")
    status: IntegrationStatus = Field(
        IntegrationStatus.CONFIGURING,
        description="Current status"
    )
    config: dict[str, Any] = Field(
        default_factory=dict,
        description="Instance configuration values"
    )
    auth_config: Optional[AuthenticationConfig] = Field(
        None,
        description="Authentication configuration"
    )
    environment: str = Field(
        "production",
        description="Environment label (sandbox, staging, production)"
    )
    enabled_actions: list[UUID] = Field(
        default_factory=list,
        description="Enabled action IDs (empty = all enabled)"
    )
    touchpoint_bindings: list["TouchpointBinding"] = Field(
        default_factory=list,
        description="Bindings to platform touchpoints"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    created_by: Optional[UUID] = Field(None, description="User who created instance")
    last_used_at: Optional[datetime] = Field(None, description="Last usage timestamp")
    error_message: Optional[str] = Field(None, description="Error message if status=error")


class TouchpointBinding(BaseModel):
    """Binding of an integration to a platform touchpoint."""

    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Binding ID")
    touchpoint_type: TouchpointType = Field(..., description="Type of touchpoint")
    touchpoint_id: UUID = Field(..., description="ID of the touchpoint entity")
    enabled: bool = Field(True, description="Whether binding is enabled")
    action_overrides: dict[UUID, dict[str, Any]] = Field(
        default_factory=dict,
        description="Per-action configuration overrides"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp"
    )


class ActionExecutionRequest(BaseModel):
    """Request to execute an action."""

    model_config = ConfigDict(populate_by_name=True)

    action_id: UUID = Field(..., description="Action to execute")
    instance_id: UUID = Field(..., description="Integration instance to use")
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Action parameters"
    )
    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Execution context (touchpoint info, user, etc.)"
    )
    idempotency_key: Optional[str] = Field(
        None,
        description="Key for idempotent execution"
    )
    timeout_override: Optional[int] = Field(
        None,
        description="Override timeout in seconds"
    )


class ActionExecutionResult(BaseModel):
    """Result of an action execution."""

    model_config = ConfigDict(populate_by_name=True)

    execution_id: UUID = Field(default_factory=uuid4, description="Execution ID")
    action_id: UUID = Field(..., description="Action that was executed")
    instance_id: UUID = Field(..., description="Integration instance used")
    success: bool = Field(..., description="Whether execution succeeded")
    data: Optional[Any] = Field(None, description="Response data")
    error_code: Optional[str] = Field(None, description="Error code if failed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    started_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Execution start time"
    )
    completed_at: Optional[datetime] = Field(None, description="Execution end time")
    duration_ms: Optional[int] = Field(None, description="Duration in milliseconds")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional execution metadata"
    )


# Update forward references
ActionParameter.model_rebuild()
IntegrationInstance.model_rebuild()
