"""Platform integration module.

This module provides organization-level integration management
and touchpoint integrations for Agents, Workflows, and Knowledge Hub.
"""

from .organization import (
    IntegrationUsageMetrics,
    OrganizationIntegrationManager,
    OrganizationIntegrationSettings,
)
from .touchpoints import (
    AgentIntegrationHandler,
    IntegrationToolDefinition,
    KnowledgeHubIntegrationHandler,
    TouchpointContext,
    TouchpointHandlerRegistry,
    TouchpointIntegrationHandler,
    WorkflowIntegrationHandler,
    get_touchpoint_handler_registry,
)

__all__ = [
    # Organization
    "OrganizationIntegrationManager",
    "OrganizationIntegrationSettings",
    "IntegrationUsageMetrics",
    # Touchpoints
    "TouchpointContext",
    "TouchpointIntegrationHandler",
    "IntegrationToolDefinition",
    "AgentIntegrationHandler",
    "WorkflowIntegrationHandler",
    "KnowledgeHubIntegrationHandler",
    "TouchpointHandlerRegistry",
    "get_touchpoint_handler_registry",
]
