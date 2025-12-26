"""Integration registry and factory.

This module provides the central registry for all integration types
and a factory for creating integration instances.
"""

from typing import Any, Optional, Type
from uuid import UUID

from .base import (
    BaseCustomTool,
    BaseDataConnector,
    BaseIntegration,
    BaseMCPServer,
    BaseSystemConnector,
)
from .models import (
    IntegrationCatalogEntry,
    IntegrationInstance,
    IntegrationType,
)


class IntegrationRegistry:
    """Central registry for all integration types.

    Manages registration and lookup of integration classes and
    their associated catalog entries.
    """

    def __init__(self):
        """Initialize the registry."""
        # Map of integration name to class
        self._integrations: dict[str, Type[BaseIntegration]] = {}
        # Map of catalog entry ID to entry
        self._catalog_entries: dict[UUID, IntegrationCatalogEntry] = {}
        # Map of integration name to catalog entry ID
        self._name_to_entry: dict[str, UUID] = {}
        # Map of integration type to list of names
        self._type_to_names: dict[IntegrationType, list[str]] = {
            t: [] for t in IntegrationType
        }

    def register(
        self,
        integration_class: Type[BaseIntegration],
        catalog_entry: Optional[IntegrationCatalogEntry] = None,
    ) -> IntegrationCatalogEntry:
        """Register an integration class.

        Args:
            integration_class: The integration class to register
            catalog_entry: Optional pre-built catalog entry

        Returns:
            The catalog entry for the integration

        Raises:
            ValueError: If integration already registered
        """
        # Get or create catalog entry
        if catalog_entry is None:
            catalog_entry = integration_class.create_catalog_entry()

        name = catalog_entry.metadata.name
        int_type = catalog_entry.integration_type

        if name in self._integrations:
            raise ValueError(f"Integration '{name}' is already registered")

        # Store the registration
        self._integrations[name] = integration_class
        self._catalog_entries[catalog_entry.id] = catalog_entry
        self._name_to_entry[name] = catalog_entry.id
        self._type_to_names[int_type].append(name)

        return catalog_entry

    def unregister(self, name: str) -> bool:
        """Unregister an integration.

        Args:
            name: Integration name

        Returns:
            True if unregistered
        """
        if name not in self._integrations:
            return False

        entry_id = self._name_to_entry.pop(name)
        entry = self._catalog_entries.pop(entry_id)
        self._type_to_names[entry.integration_type].remove(name)
        del self._integrations[name]

        return True

    def get_class(self, name: str) -> Optional[Type[BaseIntegration]]:
        """Get an integration class by name."""
        return self._integrations.get(name)

    def get_catalog_entry(self, entry_id: UUID) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by ID."""
        return self._catalog_entries.get(entry_id)

    def get_catalog_entry_by_name(self, name: str) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by name."""
        entry_id = self._name_to_entry.get(name)
        if entry_id:
            return self._catalog_entries.get(entry_id)
        return None

    def list_by_type(self, integration_type: IntegrationType) -> list[str]:
        """List integration names by type."""
        return self._type_to_names.get(integration_type, [])

    def list_all(self) -> list[str]:
        """List all integration names."""
        return list(self._integrations.keys())

    def list_catalog_entries(
        self,
        integration_type: Optional[IntegrationType] = None,
        include_private: bool = False,
    ) -> list[IntegrationCatalogEntry]:
        """List catalog entries.

        Args:
            integration_type: Filter by type
            include_private: Include non-public entries

        Returns:
            List of catalog entries
        """
        entries = list(self._catalog_entries.values())

        if integration_type:
            entries = [e for e in entries if e.integration_type == integration_type]

        if not include_private:
            entries = [e for e in entries if e.is_public]

        return entries

    def search(
        self,
        query: Optional[str] = None,
        integration_type: Optional[IntegrationType] = None,
        tags: Optional[list[str]] = None,
    ) -> list[IntegrationCatalogEntry]:
        """Search catalog entries.

        Args:
            query: Search query
            integration_type: Filter by type
            tags: Filter by tags

        Returns:
            Matching catalog entries
        """
        results = self.list_catalog_entries(integration_type)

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


class IntegrationFactory:
    """Factory for creating integration instances.

    Handles the creation and initialization of integration instances
    from catalog entries and configurations.
    """

    def __init__(self, registry: IntegrationRegistry):
        """Initialize the factory.

        Args:
            registry: The integration registry to use
        """
        self._registry = registry

    def create(
        self,
        instance: IntegrationInstance,
    ) -> BaseIntegration:
        """Create an integration from an instance configuration.

        Args:
            instance: The configured instance

        Returns:
            The integration object

        Raises:
            ValueError: If catalog entry or class not found
        """
        # Get catalog entry
        catalog_entry = self._registry.get_catalog_entry(instance.catalog_entry_id)
        if not catalog_entry:
            raise ValueError(f"Catalog entry {instance.catalog_entry_id} not found")

        # Get integration class
        integration_class = self._registry.get_class(catalog_entry.metadata.name)
        if not integration_class:
            raise ValueError(
                f"Integration class for '{catalog_entry.metadata.name}' not found"
            )

        # Create the integration
        return integration_class(instance, catalog_entry)

    def create_from_name(
        self,
        name: str,
        instance: IntegrationInstance,
    ) -> BaseIntegration:
        """Create an integration by name.

        Args:
            name: Integration name
            instance: The configured instance

        Returns:
            The integration object
        """
        catalog_entry = self._registry.get_catalog_entry_by_name(name)
        if not catalog_entry:
            raise ValueError(f"Integration '{name}' not found")

        integration_class = self._registry.get_class(name)
        if not integration_class:
            raise ValueError(f"Integration class for '{name}' not found")

        return integration_class(instance, catalog_entry)


# Global registry and factory instances
_global_registry: Optional[IntegrationRegistry] = None
_global_factory: Optional[IntegrationFactory] = None


def get_registry() -> IntegrationRegistry:
    """Get the global integration registry."""
    global _global_registry
    if _global_registry is None:
        _global_registry = IntegrationRegistry()
    return _global_registry


def get_factory() -> IntegrationFactory:
    """Get the global integration factory."""
    global _global_factory
    if _global_factory is None:
        _global_factory = IntegrationFactory(get_registry())
    return _global_factory


def register_integration(
    integration_class: Type[BaseIntegration],
    catalog_entry: Optional[IntegrationCatalogEntry] = None,
) -> IntegrationCatalogEntry:
    """Register an integration in the global registry.

    Args:
        integration_class: The integration class
        catalog_entry: Optional catalog entry

    Returns:
        The catalog entry
    """
    return get_registry().register(integration_class, catalog_entry)
