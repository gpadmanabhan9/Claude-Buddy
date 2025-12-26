"""Core integration module.

This module provides the foundational classes and models for the
standard integration interface.
"""

from .base import (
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
)
from .models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    ActionParameter,
    ActionParameterType,
    AuthenticationConfig,
    AuthenticationType,
    DataConnectorType,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
    TouchpointBinding,
    TouchpointType,
)
from .registry import (
    IntegrationFactory,
    IntegrationRegistry,
    get_factory,
    get_registry,
    register_integration,
)

__all__ = [
    # Base classes
    "BaseIntegration",
    "BaseSystemConnector",
    "BaseDataConnector",
    "BaseCustomTool",
    "BaseMCPServer",
    # Exceptions
    "IntegrationError",
    "AuthenticationError",
    "ConfigurationError",
    "ActionExecutionError",
    "ConnectionError",
    # Models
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
    # Registry
    "IntegrationRegistry",
    "IntegrationFactory",
    "get_registry",
    "get_factory",
    "register_integration",
]
