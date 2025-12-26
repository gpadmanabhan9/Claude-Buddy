"""MCP Server integration.

MCP (Model Context Protocol) Servers provide a standardized way to connect
to external tools and resources. This module implements the client-side
integration for MCP servers.
"""

import asyncio
import json
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from ...core.base import (
    ActionExecutionError,
    BaseMCPServer,
    ConfigurationError,
    ConnectionError,
)
from ...core.models import (
    ActionDefinition,
    ActionExecutionRequest,
    ActionExecutionResult,
    ActionParameter,
    ActionParameterType,
    AuthenticationType,
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationMetadata,
    IntegrationStatus,
    IntegrationType,
)


class MCPTransport(str, Enum):
    """Transport methods for MCP communication."""

    STDIO = "stdio"
    SSE = "sse"
    WEBSOCKET = "websocket"


class MCPMessage:
    """MCP protocol message."""

    def __init__(
        self,
        method: str,
        params: Optional[dict[str, Any]] = None,
        id: Optional[str] = None,
    ):
        """Initialize an MCP message.

        Args:
            method: The method name
            params: Method parameters
            id: Message ID for request/response correlation
        """
        self.method = method
        self.params = params or {}
        self.id = id

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        msg = {
            "jsonrpc": "2.0",
            "method": self.method,
        }
        if self.params:
            msg["params"] = self.params
        if self.id:
            msg["id"] = self.id
        return msg

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MCPMessage":
        """Create from dictionary."""
        return cls(
            method=data.get("method", ""),
            params=data.get("params", {}),
            id=data.get("id"),
        )


class MCPServerConnector(BaseMCPServer):
    """Client connector for MCP servers.

    Connects to MCP servers via stdio, SSE, or WebSocket transport
    to access tools and resources.
    """

    DEFAULT_TIMEOUT: float = 30.0

    def __init__(
        self,
        instance: IntegrationInstance,
        catalog_entry: IntegrationCatalogEntry,
    ):
        """Initialize the MCP server connector.

        Args:
            instance: The configured instance
            catalog_entry: The catalog entry
        """
        super().__init__(instance, catalog_entry)
        self._process: Optional[asyncio.subprocess.Process] = None
        self._transport: MCPTransport = MCPTransport.STDIO
        self._message_id: int = 0
        self._pending_requests: dict[str, asyncio.Future] = {}
        self._reader_task: Optional[asyncio.Task] = None
        self._server_info: dict[str, Any] = {}
        self._tools: list[dict[str, Any]] = []
        self._resources: list[dict[str, Any]] = []

    @classmethod
    def create_catalog_entry(cls) -> IntegrationCatalogEntry:
        """Create a basic catalog entry for MCP servers."""
        return IntegrationCatalogEntry(
            integration_type=IntegrationType.MCP_SERVER,
            metadata=IntegrationMetadata(
                name="mcp_server",
                display_name="MCP Server",
                description="Model Context Protocol server integration",
                version="1.0.0",
                supported_auth_types=[AuthenticationType.NONE],
            ),
            actions=[
                ActionDefinition(
                    name="list_tools",
                    display_name="List Tools",
                    description="List available MCP tools",
                    category="discovery",
                    parameters=[],
                ),
                ActionDefinition(
                    name="list_resources",
                    display_name="List Resources",
                    description="List available MCP resources",
                    category="discovery",
                    parameters=[],
                ),
                ActionDefinition(
                    name="call_tool",
                    display_name="Call Tool",
                    description="Call an MCP tool",
                    category="execution",
                    parameters=[
                        ActionParameter(
                            name="tool_name",
                            param_type=ActionParameterType.STRING,
                            description="Name of the tool to call",
                            required=True,
                        ),
                        ActionParameter(
                            name="arguments",
                            param_type=ActionParameterType.OBJECT,
                            description="Tool arguments",
                            required=False,
                        ),
                    ],
                ),
                ActionDefinition(
                    name="read_resource",
                    display_name="Read Resource",
                    description="Read an MCP resource",
                    category="data",
                    parameters=[
                        ActionParameter(
                            name="resource_uri",
                            param_type=ActionParameterType.STRING,
                            description="URI of the resource to read",
                            required=True,
                        ),
                    ],
                ),
            ],
            config_schema={
                "type": "object",
                "required": ["command"],
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Command to start the MCP server",
                    },
                    "args": {
                        "type": "array",
                        "description": "Command arguments",
                        "items": {"type": "string"},
                    },
                    "env": {
                        "type": "object",
                        "description": "Environment variables",
                        "additionalProperties": {"type": "string"},
                    },
                    "transport": {
                        "type": "string",
                        "enum": ["stdio", "sse", "websocket"],
                        "default": "stdio",
                    },
                    "url": {
                        "type": "string",
                        "description": "URL for SSE/WebSocket transport",
                    },
                    "timeout": {
                        "type": "number",
                        "description": "Request timeout in seconds",
                        "default": 30.0,
                    },
                },
            },
        )

    async def validate_config(self) -> tuple[bool, list[str]]:
        """Validate the instance configuration."""
        errors: list[str] = []
        config = self._instance.config
        transport = config.get("transport", "stdio")

        if transport == "stdio":
            if not config.get("command"):
                errors.append("command is required for stdio transport")
        elif transport in ["sse", "websocket"]:
            if not config.get("url"):
                errors.append("url is required for SSE/WebSocket transport")

        return len(errors) == 0, errors

    async def connect(self) -> None:
        """Connect to the MCP server."""
        is_valid, errors = await self.validate_config()
        if not is_valid:
            raise ConfigurationError(f"Invalid configuration: {', '.join(errors)}")

        config = self._instance.config
        self._transport = MCPTransport(config.get("transport", "stdio"))

        try:
            if self._transport == MCPTransport.STDIO:
                await self._connect_stdio()
            elif self._transport == MCPTransport.SSE:
                await self._connect_sse()
            elif self._transport == MCPTransport.WEBSOCKET:
                await self._connect_websocket()

            # Initialize the connection
            await self._initialize()

            self._is_connected = True
            self.update_status(IntegrationStatus.ACTIVE)

        except Exception as e:
            await self.disconnect()
            raise ConnectionError(f"Failed to connect to MCP server: {str(e)}")

    async def _connect_stdio(self) -> None:
        """Connect via stdio transport."""
        config = self._instance.config
        command = config.get("command", "")
        args = config.get("args", [])
        env = config.get("env", {})

        import os

        # Merge with current environment
        full_env = os.environ.copy()
        full_env.update(env)

        self._process = await asyncio.create_subprocess_exec(
            command,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=full_env,
        )

        # Start reader task
        self._reader_task = asyncio.create_task(self._read_messages())

    async def _connect_sse(self) -> None:
        """Connect via SSE transport."""
        # SSE connection would use httpx or similar
        raise NotImplementedError("SSE transport not yet implemented")

    async def _connect_websocket(self) -> None:
        """Connect via WebSocket transport."""
        # WebSocket connection would use websockets library
        raise NotImplementedError("WebSocket transport not yet implemented")

    async def _initialize(self) -> None:
        """Initialize the MCP connection."""
        # Send initialize request
        result = await self._send_request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {},
                    "resources": {},
                },
                "clientInfo": {
                    "name": "integration-platform",
                    "version": "1.0.0",
                },
            },
        )

        self._server_info = result.get("serverInfo", {})

        # Send initialized notification
        await self._send_notification("notifications/initialized", {})

        # Fetch available tools and resources
        await self._refresh_capabilities()

    async def _refresh_capabilities(self) -> None:
        """Refresh the list of tools and resources."""
        # Get tools
        try:
            tools_result = await self._send_request("tools/list", {})
            self._tools = tools_result.get("tools", [])
        except Exception:
            self._tools = []

        # Get resources
        try:
            resources_result = await self._send_request("resources/list", {})
            self._resources = resources_result.get("resources", [])
        except Exception:
            self._resources = []

    async def _send_request(
        self,
        method: str,
        params: dict[str, Any],
    ) -> dict[str, Any]:
        """Send a request and wait for response.

        Args:
            method: The method name
            params: Method parameters

        Returns:
            The response result
        """
        self._message_id += 1
        msg_id = str(self._message_id)

        message = MCPMessage(method=method, params=params, id=msg_id)

        # Create future for response
        future: asyncio.Future = asyncio.get_event_loop().create_future()
        self._pending_requests[msg_id] = future

        # Send message
        await self._write_message(message)

        # Wait for response with timeout
        timeout = self._instance.config.get("timeout", self.DEFAULT_TIMEOUT)
        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            del self._pending_requests[msg_id]
            raise ActionExecutionError(
                f"Request timed out: {method}",
                code="TIMEOUT",
            )

    async def _send_notification(
        self,
        method: str,
        params: dict[str, Any],
    ) -> None:
        """Send a notification (no response expected).

        Args:
            method: The method name
            params: Method parameters
        """
        message = MCPMessage(method=method, params=params)
        await self._write_message(message)

    async def _write_message(self, message: MCPMessage) -> None:
        """Write a message to the transport."""
        if self._transport == MCPTransport.STDIO and self._process:
            data = json.dumps(message.to_dict()) + "\n"
            self._process.stdin.write(data.encode())
            await self._process.stdin.drain()

    async def _read_messages(self) -> None:
        """Read messages from the transport."""
        if self._transport == MCPTransport.STDIO and self._process:
            while True:
                try:
                    line = await self._process.stdout.readline()
                    if not line:
                        break

                    data = json.loads(line.decode())
                    await self._handle_message(data)
                except Exception as e:
                    # Log error but continue reading
                    continue

    async def _handle_message(self, data: dict[str, Any]) -> None:
        """Handle an incoming message.

        Args:
            data: The message data
        """
        msg_id = data.get("id")

        if msg_id and msg_id in self._pending_requests:
            # This is a response to a request
            future = self._pending_requests.pop(msg_id)

            if "error" in data:
                future.set_exception(
                    ActionExecutionError(
                        data["error"].get("message", "Unknown error"),
                        code=str(data["error"].get("code", "ERROR")),
                    )
                )
            else:
                future.set_result(data.get("result", {}))

    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        if self._reader_task:
            self._reader_task.cancel()
            try:
                await self._reader_task
            except asyncio.CancelledError:
                pass
            self._reader_task = None

        if self._process:
            self._process.terminate()
            try:
                await asyncio.wait_for(self._process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                self._process.kill()
            self._process = None

        self._pending_requests.clear()
        self._is_connected = False
        self.update_status(IntegrationStatus.INACTIVE)

    async def health_check(self) -> tuple[bool, str]:
        """Check health of the MCP connection."""
        if not self._is_connected:
            return False, "Not connected"

        try:
            # Try to ping the server
            await self._send_request("ping", {})
            return True, "Healthy"
        except Exception as e:
            return False, f"Health check failed: {str(e)}"

    async def execute_action(
        self,
        request: ActionExecutionRequest,
    ) -> ActionExecutionResult:
        """Execute an MCP action."""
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
            if action.name == "list_tools":
                result = await self.list_tools()
            elif action.name == "list_resources":
                result = await self.list_resources()
            elif action.name == "call_tool":
                result = await self.call_tool(
                    request.parameters.get("tool_name", ""),
                    request.parameters.get("arguments", {}),
                )
            elif action.name == "read_resource":
                result = await self.read_resource(
                    request.parameters.get("resource_uri", "")
                )
            else:
                raise ActionExecutionError(
                    f"Unknown action: {action.name}",
                    code="UNKNOWN_ACTION",
                )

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

    async def list_tools(self) -> list[dict[str, Any]]:
        """List available MCP tools."""
        if not self._tools:
            await self._refresh_capabilities()
        return self._tools

    async def list_resources(self) -> list[dict[str, Any]]:
        """List available MCP resources."""
        if not self._resources:
            await self._refresh_capabilities()
        return self._resources

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """Call an MCP tool.

        Args:
            tool_name: Name of the tool
            arguments: Tool arguments

        Returns:
            Tool result
        """
        result = await self._send_request(
            "tools/call",
            {
                "name": tool_name,
                "arguments": arguments,
            },
        )
        return result.get("content", [])

    async def read_resource(
        self,
        resource_uri: str,
    ) -> Any:
        """Read an MCP resource.

        Args:
            resource_uri: URI of the resource

        Returns:
            Resource content
        """
        result = await self._send_request(
            "resources/read",
            {"uri": resource_uri},
        )
        return result.get("contents", [])

    def get_server_info(self) -> dict[str, Any]:
        """Get MCP server information."""
        return self._server_info
