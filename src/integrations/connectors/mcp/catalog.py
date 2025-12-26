"""MCP Server catalog.

This module provides a catalog of pre-built MCP server configurations
that customers can easily configure and deploy.
"""

from typing import Any, Optional
from uuid import UUID

from ...core.models import (
    AuthenticationType,
    IntegrationCatalogEntry,
    IntegrationMetadata,
    IntegrationType,
)
from .base import MCPServerConnector


class MCPServerTemplate:
    """Template for an MCP server configuration."""

    def __init__(
        self,
        name: str,
        display_name: str,
        description: str,
        command: str,
        args: Optional[list[str]] = None,
        env_vars: Optional[dict[str, str]] = None,
        required_env_vars: Optional[list[str]] = None,
        npm_package: Optional[str] = None,
        pip_package: Optional[str] = None,
        documentation_url: Optional[str] = None,
        icon_url: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ):
        """Initialize an MCP server template.

        Args:
            name: Template name (machine-readable)
            display_name: Human-readable name
            description: Template description
            command: Command to run the server
            args: Command arguments
            env_vars: Default environment variables
            required_env_vars: Environment variables that must be provided
            npm_package: NPM package to install
            pip_package: Python package to install
            documentation_url: URL to documentation
            icon_url: URL to icon
            tags: Tags for filtering
        """
        self.name = name
        self.display_name = display_name
        self.description = description
        self.command = command
        self.args = args or []
        self.env_vars = env_vars or {}
        self.required_env_vars = required_env_vars or []
        self.npm_package = npm_package
        self.pip_package = pip_package
        self.documentation_url = documentation_url
        self.icon_url = icon_url
        self.tags = tags or []

    def to_catalog_entry(self) -> IntegrationCatalogEntry:
        """Convert template to catalog entry."""
        # Build config schema with required env vars
        config_properties = {
            "command": {
                "type": "string",
                "description": "Command to start the MCP server",
                "default": self.command,
            },
            "args": {
                "type": "array",
                "description": "Command arguments",
                "items": {"type": "string"},
                "default": self.args,
            },
            "transport": {
                "type": "string",
                "enum": ["stdio", "sse", "websocket"],
                "default": "stdio",
            },
            "timeout": {
                "type": "number",
                "description": "Request timeout in seconds",
                "default": 30.0,
            },
        }

        # Add environment variable fields
        env_properties = {}
        required_fields = []

        for env_var in self.required_env_vars:
            env_properties[env_var] = {
                "type": "string",
                "description": f"Environment variable: {env_var}",
            }
            required_fields.append(env_var)

        if env_properties:
            config_properties["env"] = {
                "type": "object",
                "description": "Environment variables",
                "properties": env_properties,
                "required": required_fields,
            }

        # Get base actions from MCPServerConnector
        base_entry = MCPServerConnector.create_catalog_entry()

        return IntegrationCatalogEntry(
            integration_type=IntegrationType.MCP_SERVER,
            metadata=IntegrationMetadata(
                name=self.name,
                display_name=self.display_name,
                description=self.description,
                version="1.0.0",
                documentation_url=self.documentation_url,
                icon_url=self.icon_url,
                supported_auth_types=[AuthenticationType.NONE],
                tags=self.tags,
            ),
            actions=base_entry.actions,
            config_schema={
                "type": "object",
                "properties": config_properties,
                "required": ["command"],
            },
        )

    def get_install_command(self) -> Optional[str]:
        """Get the installation command for dependencies."""
        if self.npm_package:
            return f"npm install -g {self.npm_package}"
        elif self.pip_package:
            return f"pip install {self.pip_package}"
        return None


class MCPServerCatalog:
    """Catalog of available MCP server templates."""

    def __init__(self):
        """Initialize the catalog."""
        self._templates: dict[str, MCPServerTemplate] = {}
        self._catalog_entries: dict[UUID, IntegrationCatalogEntry] = {}
        self._template_to_entry: dict[str, UUID] = {}

        # Register built-in templates
        self._register_builtin_templates()

    def _register_builtin_templates(self) -> None:
        """Register built-in MCP server templates."""
        # Filesystem server
        self.register(
            MCPServerTemplate(
                name="filesystem",
                display_name="Filesystem",
                description="Read and write files on the local filesystem",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/dir"],
                npm_package="@modelcontextprotocol/server-filesystem",
                tags=["files", "storage", "local"],
                documentation_url="https://github.com/modelcontextprotocol/servers",
            )
        )

        # Git server
        self.register(
            MCPServerTemplate(
                name="git",
                display_name="Git",
                description="Interact with Git repositories",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-git"],
                npm_package="@modelcontextprotocol/server-git",
                tags=["git", "version-control", "repositories"],
            )
        )

        # GitHub server
        self.register(
            MCPServerTemplate(
                name="github",
                display_name="GitHub",
                description="Interact with GitHub repositories, issues, and PRs",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-github"],
                npm_package="@modelcontextprotocol/server-github",
                required_env_vars=["GITHUB_TOKEN"],
                tags=["github", "repositories", "issues", "pull-requests"],
            )
        )

        # PostgreSQL server
        self.register(
            MCPServerTemplate(
                name="postgres",
                display_name="PostgreSQL",
                description="Query PostgreSQL databases",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-postgres"],
                npm_package="@modelcontextprotocol/server-postgres",
                required_env_vars=["POSTGRES_CONNECTION_STRING"],
                tags=["database", "sql", "postgresql"],
            )
        )

        # Slack server
        self.register(
            MCPServerTemplate(
                name="slack",
                display_name="Slack",
                description="Interact with Slack workspaces",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-slack"],
                npm_package="@modelcontextprotocol/server-slack",
                required_env_vars=["SLACK_BOT_TOKEN"],
                tags=["slack", "messaging", "communication"],
            )
        )

        # Brave Search server
        self.register(
            MCPServerTemplate(
                name="brave-search",
                display_name="Brave Search",
                description="Web search using Brave Search API",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-brave-search"],
                npm_package="@modelcontextprotocol/server-brave-search",
                required_env_vars=["BRAVE_API_KEY"],
                tags=["search", "web", "brave"],
            )
        )

        # Fetch server
        self.register(
            MCPServerTemplate(
                name="fetch",
                display_name="Fetch",
                description="Fetch and process web content",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-fetch"],
                npm_package="@modelcontextprotocol/server-fetch",
                tags=["web", "http", "fetch"],
            )
        )

        # Memory server
        self.register(
            MCPServerTemplate(
                name="memory",
                display_name="Memory",
                description="Persistent memory storage for conversations",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-memory"],
                npm_package="@modelcontextprotocol/server-memory",
                tags=["memory", "storage", "persistence"],
            )
        )

    def register(
        self,
        template: MCPServerTemplate,
    ) -> IntegrationCatalogEntry:
        """Register an MCP server template.

        Args:
            template: The template to register

        Returns:
            The catalog entry for the template

        Raises:
            ValueError: If template already exists
        """
        if template.name in self._templates:
            raise ValueError(f"Template '{template.name}' already registered")

        entry = template.to_catalog_entry()
        self._templates[template.name] = template
        self._catalog_entries[entry.id] = entry
        self._template_to_entry[template.name] = entry.id

        return entry

    def unregister(self, name: str) -> bool:
        """Unregister a template.

        Args:
            name: Template name

        Returns:
            True if unregistered
        """
        if name not in self._templates:
            return False

        entry_id = self._template_to_entry.pop(name)
        del self._catalog_entries[entry_id]
        del self._templates[name]
        return True

    def get_template(self, name: str) -> Optional[MCPServerTemplate]:
        """Get a template by name."""
        return self._templates.get(name)

    def get_catalog_entry(self, entry_id: UUID) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by ID."""
        return self._catalog_entries.get(entry_id)

    def get_catalog_entry_by_name(self, name: str) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by template name."""
        entry_id = self._template_to_entry.get(name)
        if entry_id:
            return self._catalog_entries.get(entry_id)
        return None

    def list_templates(self) -> list[str]:
        """List all template names."""
        return list(self._templates.keys())

    def list_catalog_entries(self) -> list[IntegrationCatalogEntry]:
        """List all catalog entries."""
        return list(self._catalog_entries.values())

    def search(
        self,
        query: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> list[IntegrationCatalogEntry]:
        """Search templates.

        Args:
            query: Search query
            tags: Filter by tags

        Returns:
            Matching catalog entries
        """
        results = list(self._catalog_entries.values())

        if query:
            query_lower = query.lower()
            results = [
                e
                for e in results
                if query_lower in e.metadata.name.lower()
                or query_lower in e.metadata.display_name.lower()
                or query_lower in e.metadata.description.lower()
            ]

        if tags:
            results = [
                e
                for e in results
                if all(tag in e.metadata.tags for tag in tags)
            ]

        return results


# Global catalog instance
_mcp_catalog: Optional[MCPServerCatalog] = None


def get_mcp_catalog() -> MCPServerCatalog:
    """Get the global MCP server catalog."""
    global _mcp_catalog
    if _mcp_catalog is None:
        _mcp_catalog = MCPServerCatalog()
    return _mcp_catalog
