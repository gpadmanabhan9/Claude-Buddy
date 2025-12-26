"""Data Connector module.

Data Connectors provide access to databases and storage systems
with standardized interfaces for query execution and data retrieval.
"""

from .base import DataConnector
from .database import (
    MongoDBConnector,
    MSSQLConnector,
    MySQLConnector,
    PostgreSQLConnector,
    SQLDatabaseConnector,
)
from .storage import (
    AzureBlobConnector,
    GCSConnector,
    S3Connector,
    StorageConnector,
)

__all__ = [
    # Base
    "DataConnector",
    # SQL Databases
    "SQLDatabaseConnector",
    "PostgreSQLConnector",
    "MySQLConnector",
    "MSSQLConnector",
    # NoSQL
    "MongoDBConnector",
    # Storage
    "StorageConnector",
    "S3Connector",
    "AzureBlobConnector",
    "GCSConnector",
]
