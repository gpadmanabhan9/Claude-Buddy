"""Credential storage and management.

This module provides secure credential storage and retrieval
with encryption and secret management capabilities.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class CredentialEntry(BaseModel):
    """A stored credential entry."""

    id: UUID = Field(..., description="Credential ID")
    integration_instance_id: UUID = Field(..., description="Associated integration instance")
    organization_id: UUID = Field(..., description="Owning organization")
    name: str = Field(..., description="Credential name/label")
    encrypted_data: bytes = Field(..., description="Encrypted credential data")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = Field(None, description="Credential expiration")
    rotated_at: Optional[datetime] = Field(None, description="Last rotation time")
    metadata: dict[str, Any] = Field(default_factory=dict)


class CredentialStore(ABC):
    """Abstract base class for credential storage backends.

    Implementations should handle encryption, secure storage,
    and retrieval of credentials.
    """

    @abstractmethod
    async def store(
        self,
        integration_instance_id: UUID,
        organization_id: UUID,
        name: str,
        credentials: dict[str, Any],
        expires_at: Optional[datetime] = None,
    ) -> UUID:
        """Store credentials securely.

        Args:
            integration_instance_id: The integration instance ID
            organization_id: The organization ID
            name: Name/label for the credentials
            credentials: The credential data to store
            expires_at: Optional expiration time

        Returns:
            The credential entry ID
        """
        pass

    @abstractmethod
    async def retrieve(
        self,
        credential_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Retrieve credentials.

        Args:
            credential_id: The credential ID
            organization_id: The organization ID (for access control)

        Returns:
            The decrypted credential data

        Raises:
            CredentialNotFoundError: If credential doesn't exist
            CredentialAccessDeniedError: If organization doesn't own credential
        """
        pass

    @abstractmethod
    async def delete(
        self,
        credential_id: UUID,
        organization_id: UUID,
    ) -> bool:
        """Delete credentials.

        Args:
            credential_id: The credential ID
            organization_id: The organization ID

        Returns:
            True if deleted, False if not found
        """
        pass

    @abstractmethod
    async def rotate(
        self,
        credential_id: UUID,
        organization_id: UUID,
        new_credentials: dict[str, Any],
    ) -> bool:
        """Rotate credentials.

        Args:
            credential_id: The credential ID
            organization_id: The organization ID
            new_credentials: The new credential data

        Returns:
            True if rotated successfully
        """
        pass

    @abstractmethod
    async def list_for_instance(
        self,
        integration_instance_id: UUID,
        organization_id: UUID,
    ) -> list[CredentialEntry]:
        """List credentials for an integration instance.

        Args:
            integration_instance_id: The integration instance ID
            organization_id: The organization ID

        Returns:
            List of credential entries (without decrypted data)
        """
        pass


class CredentialNotFoundError(Exception):
    """Credential not found."""

    pass


class CredentialAccessDeniedError(Exception):
    """Access to credential denied."""

    pass


class InMemoryCredentialStore(CredentialStore):
    """In-memory credential store for development/testing.

    WARNING: This is NOT secure for production use.
    Credentials are stored unencrypted in memory.
    """

    def __init__(self):
        """Initialize in-memory store."""
        self._credentials: dict[UUID, tuple[CredentialEntry, dict[str, Any]]] = {}

    async def store(
        self,
        integration_instance_id: UUID,
        organization_id: UUID,
        name: str,
        credentials: dict[str, Any],
        expires_at: Optional[datetime] = None,
    ) -> UUID:
        """Store credentials in memory."""
        from uuid import uuid4

        credential_id = uuid4()
        entry = CredentialEntry(
            id=credential_id,
            integration_instance_id=integration_instance_id,
            organization_id=organization_id,
            name=name,
            encrypted_data=b"",  # Not actually encrypted
            expires_at=expires_at,
        )
        self._credentials[credential_id] = (entry, credentials)
        return credential_id

    async def retrieve(
        self,
        credential_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Retrieve credentials from memory."""
        if credential_id not in self._credentials:
            raise CredentialNotFoundError(f"Credential {credential_id} not found")

        entry, creds = self._credentials[credential_id]
        if entry.organization_id != organization_id:
            raise CredentialAccessDeniedError("Access denied")

        return creds

    async def delete(
        self,
        credential_id: UUID,
        organization_id: UUID,
    ) -> bool:
        """Delete credentials from memory."""
        if credential_id not in self._credentials:
            return False

        entry, _ = self._credentials[credential_id]
        if entry.organization_id != organization_id:
            raise CredentialAccessDeniedError("Access denied")

        del self._credentials[credential_id]
        return True

    async def rotate(
        self,
        credential_id: UUID,
        organization_id: UUID,
        new_credentials: dict[str, Any],
    ) -> bool:
        """Rotate credentials in memory."""
        if credential_id not in self._credentials:
            raise CredentialNotFoundError(f"Credential {credential_id} not found")

        entry, _ = self._credentials[credential_id]
        if entry.organization_id != organization_id:
            raise CredentialAccessDeniedError("Access denied")

        entry.rotated_at = datetime.utcnow()
        entry.updated_at = datetime.utcnow()
        self._credentials[credential_id] = (entry, new_credentials)
        return True

    async def list_for_instance(
        self,
        integration_instance_id: UUID,
        organization_id: UUID,
    ) -> list[CredentialEntry]:
        """List credentials for an instance."""
        return [
            entry
            for entry, _ in self._credentials.values()
            if entry.integration_instance_id == integration_instance_id
            and entry.organization_id == organization_id
        ]
