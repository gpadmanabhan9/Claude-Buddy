"""System Connector catalog management.

This module provides the catalog of available system connectors
and utilities for registering and discovering connectors.
"""

from typing import Optional, Type
from uuid import UUID

from ...core.models import IntegrationCatalogEntry, IntegrationType
from .base import SystemConnector


class SystemConnectorCatalog:
    """Catalog of available system connectors.

    The catalog manages registration and discovery of system connector types.
    Each system type (QNXT, Salesforce, etc.) is registered once in the catalog,
    and multiple instances can be created from each catalog entry.
    """

    def __init__(self):
        """Initialize the catalog."""
        self._connectors: dict[str, Type[SystemConnector]] = {}
        self._catalog_entries: dict[UUID, IntegrationCatalogEntry] = {}

    def register(
        self,
        connector_class: Type[SystemConnector],
    ) -> IntegrationCatalogEntry:
        """Register a system connector type.

        Args:
            connector_class: The connector class to register

        Returns:
            The catalog entry for the registered connector

        Raises:
            ValueError: If a connector with the same name already exists
        """
        system_name = connector_class.get_system_name()

        if system_name in self._connectors:
            raise ValueError(f"Connector '{system_name}' is already registered")

        # Create catalog entry
        entry = connector_class.create_catalog_entry()

        # Store in catalog
        self._connectors[system_name] = connector_class
        self._catalog_entries[entry.id] = entry

        return entry

    def unregister(self, system_name: str) -> bool:
        """Unregister a system connector type.

        Args:
            system_name: The system name to unregister

        Returns:
            True if unregistered, False if not found
        """
        if system_name not in self._connectors:
            return False

        # Find and remove catalog entry
        connector_class = self._connectors[system_name]
        for entry_id, entry in list(self._catalog_entries.items()):
            if entry.metadata.name == system_name:
                del self._catalog_entries[entry_id]
                break

        del self._connectors[system_name]
        return True

    def get_connector_class(
        self,
        system_name: str,
    ) -> Optional[Type[SystemConnector]]:
        """Get a connector class by system name.

        Args:
            system_name: The system name

        Returns:
            The connector class or None if not found
        """
        return self._connectors.get(system_name)

    def get_catalog_entry(
        self,
        entry_id: UUID,
    ) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by ID.

        Args:
            entry_id: The catalog entry ID

        Returns:
            The catalog entry or None if not found
        """
        return self._catalog_entries.get(entry_id)

    def get_catalog_entry_by_name(
        self,
        system_name: str,
    ) -> Optional[IntegrationCatalogEntry]:
        """Get a catalog entry by system name.

        Args:
            system_name: The system name

        Returns:
            The catalog entry or None if not found
        """
        for entry in self._catalog_entries.values():
            if entry.metadata.name == system_name:
                return entry
        return None

    def list_connectors(self) -> list[str]:
        """List all registered connector names.

        Returns:
            List of system names
        """
        return list(self._connectors.keys())

    def list_catalog_entries(
        self,
        include_private: bool = False,
    ) -> list[IntegrationCatalogEntry]:
        """List all catalog entries.

        Args:
            include_private: Whether to include non-public entries

        Returns:
            List of catalog entries
        """
        entries = list(self._catalog_entries.values())
        if not include_private:
            entries = [e for e in entries if e.is_public]
        return entries

    def search(
        self,
        query: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> list[IntegrationCatalogEntry]:
        """Search catalog entries.

        Args:
            query: Search query string (matches name, display_name, description)
            tags: Filter by tags (entries must have all specified tags)

        Returns:
            List of matching catalog entries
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
_system_connector_catalog: Optional[SystemConnectorCatalog] = None


def get_system_connector_catalog() -> SystemConnectorCatalog:
    """Get the global system connector catalog.

    Returns:
        The global catalog instance
    """
    global _system_connector_catalog
    if _system_connector_catalog is None:
        _system_connector_catalog = SystemConnectorCatalog()
    return _system_connector_catalog


def register_system_connector(
    connector_class: Type[SystemConnector],
) -> IntegrationCatalogEntry:
    """Register a system connector in the global catalog.

    Args:
        connector_class: The connector class to register

    Returns:
        The catalog entry for the registered connector
    """
    catalog = get_system_connector_catalog()
    return catalog.register(connector_class)
