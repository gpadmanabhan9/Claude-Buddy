"""System Connector module.

System Connectors connect to predefined enterprise systems
with catalog-defined actions and authentication methods.
"""

from .base import SystemConnector
from .catalog import (
    SystemConnectorCatalog,
    get_system_connector_catalog,
    register_system_connector,
)
from .instance import (
    SystemConnectorInstanceManager,
    get_instance_manager,
)

__all__ = [
    # Base
    "SystemConnector",
    # Catalog
    "SystemConnectorCatalog",
    "get_system_connector_catalog",
    "register_system_connector",
    # Instance management
    "SystemConnectorInstanceManager",
    "get_instance_manager",
]
