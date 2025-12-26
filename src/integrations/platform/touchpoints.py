"""Platform touchpoint integrations.

This module provides the interface for integrating connectors with
platform touchpoints: Agents, Workflows, Knowledge Hub, and APIs.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from ..core.base import BaseIntegration
from ..core.models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    IntegrationInstance,
    TouchpointBinding,
    TouchpointType,
)


class TouchpointContext(BaseModel):
    """Context for a touchpoint execution."""

    touchpoint_type: TouchpointType = Field(..., description="Type of touchpoint")
    touchpoint_id: UUID = Field(..., description="Touchpoint ID")
    organization_id: UUID = Field(..., description="Organization ID")
    user_id: Optional[UUID] = Field(None, description="User ID if applicable")
    session_id: Optional[str] = Field(None, description="Session ID")
    request_id: str = Field(..., description="Unique request ID")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class IntegrationToolDefinition(BaseModel):
    """Tool definition for LLM consumption.

    This represents an integration action as a tool that can be
    used by agents or LLMs.
    """

    name: str = Field(..., description="Tool name")
    description: str = Field(..., description="Tool description")
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="JSON Schema for parameters",
    )
    instance_id: UUID = Field(..., description="Integration instance ID")
    action_id: UUID = Field(..., description="Action ID")
    category: str = Field("default", description="Tool category")
    requires_confirmation: bool = Field(False, description="Requires user confirmation")


class TouchpointIntegrationHandler(ABC):
    """Abstract handler for touchpoint integrations.

    Each touchpoint type implements this handler to manage
    how integrations are accessed and executed.
    """

    touchpoint_type: TouchpointType

    @abstractmethod
    async def get_available_tools(
        self,
        context: TouchpointContext,
        instances: list[IntegrationInstance],
    ) -> list[IntegrationToolDefinition]:
        """Get available tools for the touchpoint.

        Args:
            context: Touchpoint context
            instances: Bound integration instances

        Returns:
            List of tool definitions
        """
        pass

    @abstractmethod
    async def execute_tool(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        context: TouchpointContext,
        integration: BaseIntegration,
    ) -> ActionExecutionResult:
        """Execute a tool.

        Args:
            tool_name: Name of the tool
            parameters: Tool parameters
            context: Touchpoint context
            integration: The integration to use

        Returns:
            Execution result
        """
        pass

    def build_tool_definition(
        self,
        action: ActionDefinition,
        instance: IntegrationInstance,
        name_prefix: Optional[str] = None,
    ) -> IntegrationToolDefinition:
        """Build a tool definition from an action.

        Args:
            action: The action definition
            instance: The integration instance
            name_prefix: Optional prefix for tool name

        Returns:
            Tool definition
        """
        # Build parameter schema
        properties = {}
        required = []

        for param in action.parameters:
            # Skip internal parameters
            if param.name.startswith("_"):
                continue

            prop = {
                "type": param.param_type.value,
                "description": param.description,
            }

            if param.default is not None:
                prop["default"] = param.default

            if param.enum_values:
                prop["enum"] = param.enum_values

            properties[param.name] = prop

            if param.required:
                required.append(param.name)

        # Build tool name
        tool_name = action.name
        if name_prefix:
            tool_name = f"{name_prefix}_{tool_name}"

        return IntegrationToolDefinition(
            name=tool_name,
            description=action.description,
            parameters={
                "type": "object",
                "properties": properties,
                "required": required,
            },
            instance_id=instance.id,
            action_id=action.id,
            category=action.category,
            requires_confirmation=action.requires_confirmation,
        )


class AgentIntegrationHandler(TouchpointIntegrationHandler):
    """Handler for Agent touchpoint integrations.

    Manages how integrations are exposed as tools to AI agents.
    """

    touchpoint_type = TouchpointType.AGENT

    async def get_available_tools(
        self,
        context: TouchpointContext,
        instances: list[IntegrationInstance],
    ) -> list[IntegrationToolDefinition]:
        """Get tools available to the agent."""
        tools = []

        for instance in instances:
            # Get the binding for this touchpoint
            binding = self._get_binding(instance, context.touchpoint_id)
            if not binding or not binding.enabled:
                continue

            # Get actions from the instance
            # Note: In real implementation, we'd have access to the catalog entry
            for action in self._get_actions_for_instance(instance, binding):
                tool = self.build_tool_definition(
                    action,
                    instance,
                    name_prefix=instance.name.lower().replace(" ", "_"),
                )
                tools.append(tool)

        return tools

    async def execute_tool(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        context: TouchpointContext,
        integration: BaseIntegration,
    ) -> ActionExecutionResult:
        """Execute a tool for the agent."""
        # Find the action
        action = integration.get_action_by_name(tool_name)
        if not action:
            # Try without prefix
            parts = tool_name.split("_", 1)
            if len(parts) > 1:
                action = integration.get_action_by_name(parts[1])

        if not action:
            return ActionExecutionResult(
                action_id=UUID("00000000-0000-0000-0000-000000000000"),
                instance_id=integration.instance.id,
                success=False,
                error_code="TOOL_NOT_FOUND",
                error_message=f"Tool {tool_name} not found",
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow(),
            )

        # Execute the action
        request = ActionExecutionRequest(
            action_id=action.id,
            instance_id=integration.instance.id,
            parameters=parameters,
            context={
                "touchpoint_type": context.touchpoint_type.value,
                "touchpoint_id": str(context.touchpoint_id),
                "user_id": str(context.user_id) if context.user_id else None,
                "session_id": context.session_id,
                "request_id": context.request_id,
            },
        )

        return await integration.execute_action(request)

    def _get_binding(
        self,
        instance: IntegrationInstance,
        touchpoint_id: UUID,
    ) -> Optional[TouchpointBinding]:
        """Get the binding for a touchpoint."""
        for binding in instance.touchpoint_bindings:
            if (
                binding.touchpoint_type == TouchpointType.AGENT
                and binding.touchpoint_id == touchpoint_id
            ):
                return binding
        return None

    def _get_actions_for_instance(
        self,
        instance: IntegrationInstance,
        binding: TouchpointBinding,
    ) -> list[ActionDefinition]:
        """Get actions for an instance (placeholder)."""
        # In real implementation, this would fetch from catalog
        return []


class WorkflowIntegrationHandler(TouchpointIntegrationHandler):
    """Handler for Workflow touchpoint integrations.

    Manages how integrations are used as steps in workflows.
    """

    touchpoint_type = TouchpointType.WORKFLOW

    async def get_available_tools(
        self,
        context: TouchpointContext,
        instances: list[IntegrationInstance],
    ) -> list[IntegrationToolDefinition]:
        """Get tools available for workflow steps."""
        tools = []

        for instance in instances:
            binding = self._get_binding(instance, context.touchpoint_id)
            if not binding or not binding.enabled:
                continue

            for action in self._get_actions_for_instance(instance, binding):
                tool = self.build_tool_definition(action, instance)
                tools.append(tool)

        return tools

    async def execute_tool(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        context: TouchpointContext,
        integration: BaseIntegration,
    ) -> ActionExecutionResult:
        """Execute a workflow step."""
        action = integration.get_action_by_name(tool_name)

        if not action:
            return ActionExecutionResult(
                action_id=UUID("00000000-0000-0000-0000-000000000000"),
                instance_id=integration.instance.id,
                success=False,
                error_code="ACTION_NOT_FOUND",
                error_message=f"Action {tool_name} not found",
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow(),
            )

        request = ActionExecutionRequest(
            action_id=action.id,
            instance_id=integration.instance.id,
            parameters=parameters,
            context={
                "touchpoint_type": context.touchpoint_type.value,
                "touchpoint_id": str(context.touchpoint_id),
                "request_id": context.request_id,
                "workflow_metadata": context.metadata,
            },
        )

        return await integration.execute_action(request)

    def _get_binding(
        self,
        instance: IntegrationInstance,
        touchpoint_id: UUID,
    ) -> Optional[TouchpointBinding]:
        """Get the binding for a touchpoint."""
        for binding in instance.touchpoint_bindings:
            if (
                binding.touchpoint_type == TouchpointType.WORKFLOW
                and binding.touchpoint_id == touchpoint_id
            ):
                return binding
        return None

    def _get_actions_for_instance(
        self,
        instance: IntegrationInstance,
        binding: TouchpointBinding,
    ) -> list[ActionDefinition]:
        """Get actions for an instance (placeholder)."""
        return []


class KnowledgeHubIntegrationHandler(TouchpointIntegrationHandler):
    """Handler for Knowledge Hub touchpoint integrations.

    Manages how integrations provide data sources for the Knowledge Hub.
    """

    touchpoint_type = TouchpointType.KNOWLEDGE_HUB

    async def get_available_tools(
        self,
        context: TouchpointContext,
        instances: list[IntegrationInstance],
    ) -> list[IntegrationToolDefinition]:
        """Get data source tools for Knowledge Hub."""
        tools = []

        for instance in instances:
            binding = self._get_binding(instance, context.touchpoint_id)
            if not binding or not binding.enabled:
                continue

            # Filter to data-related actions
            for action in self._get_data_actions(instance, binding):
                tool = self.build_tool_definition(action, instance)
                tools.append(tool)

        return tools

    async def execute_tool(
        self,
        tool_name: str,
        parameters: dict[str, Any],
        context: TouchpointContext,
        integration: BaseIntegration,
    ) -> ActionExecutionResult:
        """Execute a Knowledge Hub data retrieval."""
        action = integration.get_action_by_name(tool_name)

        if not action:
            return ActionExecutionResult(
                action_id=UUID("00000000-0000-0000-0000-000000000000"),
                instance_id=integration.instance.id,
                success=False,
                error_code="ACTION_NOT_FOUND",
                error_message=f"Action {tool_name} not found",
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow(),
            )

        request = ActionExecutionRequest(
            action_id=action.id,
            instance_id=integration.instance.id,
            parameters=parameters,
            context={
                "touchpoint_type": context.touchpoint_type.value,
                "touchpoint_id": str(context.touchpoint_id),
                "request_id": context.request_id,
                "dataset_id": context.metadata.get("dataset_id"),
            },
        )

        return await integration.execute_action(request)

    def _get_binding(
        self,
        instance: IntegrationInstance,
        touchpoint_id: UUID,
    ) -> Optional[TouchpointBinding]:
        """Get the binding for a touchpoint."""
        for binding in instance.touchpoint_bindings:
            if (
                binding.touchpoint_type == TouchpointType.KNOWLEDGE_HUB
                and binding.touchpoint_id == touchpoint_id
            ):
                return binding
        return None

    def _get_data_actions(
        self,
        instance: IntegrationInstance,
        binding: TouchpointBinding,
    ) -> list[ActionDefinition]:
        """Get data-related actions for Knowledge Hub."""
        # Filter to actions tagged as data retrieval
        return []


class TouchpointHandlerRegistry:
    """Registry of touchpoint handlers."""

    def __init__(self):
        """Initialize the registry."""
        self._handlers: dict[TouchpointType, TouchpointIntegrationHandler] = {}

        # Register default handlers
        self.register(AgentIntegrationHandler())
        self.register(WorkflowIntegrationHandler())
        self.register(KnowledgeHubIntegrationHandler())

    def register(self, handler: TouchpointIntegrationHandler) -> None:
        """Register a handler."""
        self._handlers[handler.touchpoint_type] = handler

    def get_handler(
        self,
        touchpoint_type: TouchpointType,
    ) -> Optional[TouchpointIntegrationHandler]:
        """Get a handler by type."""
        return self._handlers.get(touchpoint_type)

    def list_handlers(self) -> list[TouchpointIntegrationHandler]:
        """List all handlers."""
        return list(self._handlers.values())


# Global handler registry
_handler_registry: Optional[TouchpointHandlerRegistry] = None


def get_touchpoint_handler_registry() -> TouchpointHandlerRegistry:
    """Get the global touchpoint handler registry."""
    global _handler_registry
    if _handler_registry is None:
        _handler_registry = TouchpointHandlerRegistry()
    return _handler_registry
