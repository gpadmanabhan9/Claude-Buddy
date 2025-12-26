"""System Connector instance management.

This module provides management of system connector instances
including creation, configuration, and lifecycle management.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from ...core.models import (
    AuthenticationConfig,
    IntegrationInstance,
    IntegrationStatus,
    TouchpointBinding,
)
from .base import SystemConnector
from .catalog import SystemConnectorCatalog, get_system_connector_catalog


class SystemConnectorInstanceManager:
    """Manager for system connector instances.

    Handles the lifecycle of connector instances including creation,
    configuration, activation, and deactivation.
    """

    def __init__(
        self,
        catalog: Optional[SystemConnectorCatalog] = None,
    ):
        """Initialize the instance manager.

        Args:
            catalog: The catalog to use (defaults to global catalog)
        """
        self._catalog = catalog or get_system_connector_catalog()
        self._instances: dict[UUID, IntegrationInstance] = {}
        self._active_connectors: dict[UUID, SystemConnector] = {}

    def create_instance(
        self,
        system_name: str,
        organization_id: UUID,
        name: str,
        config: dict[str, Any],
        auth_config: Optional[AuthenticationConfig] = None,
        description: str = "",
        environment: str = "production",
        created_by: Optional[UUID] = None,
    ) -> IntegrationInstance:
        """Create a new connector instance.

        Args:
            system_name: The system type name
            organization_id: The owning organization ID
            name: Instance name (e.g., 'QNXT Sandbox')
            config: Instance configuration
            auth_config: Authentication configuration
            description: Instance description
            environment: Environment label
            created_by: User who created the instance

        Returns:
            The created instance

        Raises:
            ValueError: If system type not found
        """
        # Get catalog entry
        catalog_entry = self._catalog.get_catalog_entry_by_name(system_name)
        if not catalog_entry:
            raise ValueError(f"System connector '{system_name}' not found in catalog")

        # Create instance
        instance = IntegrationInstance(
            id=uuid4(),
            catalog_entry_id=catalog_entry.id,
            organization_id=organization_id,
            name=name,
            description=description,
            status=IntegrationStatus.CONFIGURING,
            config=config,
            auth_config=auth_config,
            environment=environment,
            created_by=created_by,
        )

        self._instances[instance.id] = instance
        return instance

    def get_instance(self, instance_id: UUID) -> Optional[IntegrationInstance]:
        """Get an instance by ID.

        Args:
            instance_id: The instance ID

        Returns:
            The instance or None if not found
        """
        return self._instances.get(instance_id)

    def list_instances(
        self,
        organization_id: Optional[UUID] = None,
        system_name: Optional[str] = None,
        status: Optional[IntegrationStatus] = None,
        environment: Optional[str] = None,
    ) -> list[IntegrationInstance]:
        """List instances with optional filters.

        Args:
            organization_id: Filter by organization
            system_name: Filter by system type
            status: Filter by status
            environment: Filter by environment

        Returns:
            List of matching instances
        """
        results = list(self._instances.values())

        if organization_id:
            results = [i for i in results if i.organization_id == organization_id]

        if system_name:
            catalog_entry = self._catalog.get_catalog_entry_by_name(system_name)
            if catalog_entry:
                results = [i for i in results if i.catalog_entry_id == catalog_entry.id]
            else:
                results = []

        if status:
            results = [i for i in results if i.status == status]

        if environment:
            results = [i for i in results if i.environment == environment]

        return results

    def update_instance(
        self,
        instance_id: UUID,
        name: Optional[str] = None,
        description: Optional[str] = None,
        config: Optional[dict[str, Any]] = None,
        auth_config: Optional[AuthenticationConfig] = None,
        environment: Optional[str] = None,
        enabled_actions: Optional[list[UUID]] = None,
    ) -> Optional[IntegrationInstance]:
        """Update an instance.

        Args:
            instance_id: The instance ID
            name: New name
            description: New description
            config: New configuration (merged with existing)
            auth_config: New auth configuration
            environment: New environment
            enabled_actions: New enabled actions list

        Returns:
            The updated instance or None if not found
        """
        instance = self._instances.get(instance_id)
        if not instance:
            return None

        if name is not None:
            instance.name = name
        if description is not None:
            instance.description = description
        if config is not None:
            instance.config.update(config)
        if auth_config is not None:
            instance.auth_config = auth_config
        if environment is not None:
            instance.environment = environment
        if enabled_actions is not None:
            instance.enabled_actions = enabled_actions

        instance.updated_at = datetime.utcnow()

        # If instance was active, reconnect with new config
        if instance_id in self._active_connectors:
            # Mark as needing reconfiguration
            instance.status = IntegrationStatus.CONFIGURING

        return instance

    def delete_instance(self, instance_id: UUID) -> bool:
        """Delete an instance.

        Args:
            instance_id: The instance ID

        Returns:
            True if deleted, False if not found
        """
        if instance_id not in self._instances:
            return False

        # Deactivate if active
        if instance_id in self._active_connectors:
            import asyncio

            asyncio.create_task(self.deactivate_instance(instance_id))

        del self._instances[instance_id]
        return True

    async def activate_instance(
        self,
        instance_id: UUID,
    ) -> SystemConnector:
        """Activate an instance (connect to the system).

        Args:
            instance_id: The instance ID

        Returns:
            The active connector

        Raises:
            ValueError: If instance not found
            ConnectionError: If connection fails
        """
        instance = self._instances.get(instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        # Get connector class and catalog entry
        catalog_entry = self._catalog.get_catalog_entry(instance.catalog_entry_id)
        if not catalog_entry:
            raise ValueError("Catalog entry not found for instance")

        connector_class = self._catalog.get_connector_class(catalog_entry.metadata.name)
        if not connector_class:
            raise ValueError("Connector class not found for instance")

        # Create and connect
        connector = connector_class(instance, catalog_entry)
        await connector.connect()

        self._active_connectors[instance_id] = connector
        return connector

    async def deactivate_instance(self, instance_id: UUID) -> bool:
        """Deactivate an instance (disconnect from the system).

        Args:
            instance_id: The instance ID

        Returns:
            True if deactivated, False if not active
        """
        connector = self._active_connectors.get(instance_id)
        if not connector:
            return False

        await connector.disconnect()
        del self._active_connectors[instance_id]
        return True

    def get_active_connector(
        self,
        instance_id: UUID,
    ) -> Optional[SystemConnector]:
        """Get an active connector by instance ID.

        Args:
            instance_id: The instance ID

        Returns:
            The active connector or None
        """
        return self._active_connectors.get(instance_id)

    def add_touchpoint_binding(
        self,
        instance_id: UUID,
        binding: TouchpointBinding,
    ) -> bool:
        """Add a touchpoint binding to an instance.

        Args:
            instance_id: The instance ID
            binding: The binding to add

        Returns:
            True if added, False if instance not found
        """
        instance = self._instances.get(instance_id)
        if not instance:
            return False

        # Check for existing binding to same touchpoint
        for existing in instance.touchpoint_bindings:
            if (
                existing.touchpoint_type == binding.touchpoint_type
                and existing.touchpoint_id == binding.touchpoint_id
            ):
                # Update existing binding
                existing.enabled = binding.enabled
                existing.action_overrides = binding.action_overrides
                instance.updated_at = datetime.utcnow()
                return True

        # Add new binding
        instance.touchpoint_bindings.append(binding)
        instance.updated_at = datetime.utcnow()
        return True

    def remove_touchpoint_binding(
        self,
        instance_id: UUID,
        binding_id: UUID,
    ) -> bool:
        """Remove a touchpoint binding from an instance.

        Args:
            instance_id: The instance ID
            binding_id: The binding ID to remove

        Returns:
            True if removed, False if not found
        """
        instance = self._instances.get(instance_id)
        if not instance:
            return False

        for i, binding in enumerate(instance.touchpoint_bindings):
            if binding.id == binding_id:
                instance.touchpoint_bindings.pop(i)
                instance.updated_at = datetime.utcnow()
                return True

        return False


# Global instance manager
_instance_manager: Optional[SystemConnectorInstanceManager] = None


def get_instance_manager() -> SystemConnectorInstanceManager:
    """Get the global instance manager.

    Returns:
        The global instance manager
    """
    global _instance_manager
    if _instance_manager is None:
        _instance_manager = SystemConnectorInstanceManager()
    return _instance_manager
