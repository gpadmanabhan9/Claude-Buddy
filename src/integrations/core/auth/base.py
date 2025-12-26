"""Base authentication provider interface.

This module defines the abstract base class for authentication providers
that handle various authentication methods for integrations.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from ..models import AuthenticationConfig, AuthenticationType


class AuthProvider(ABC):
    """Abstract base class for authentication providers.

    Authentication providers handle the mechanics of different auth methods
    including credential management, token refresh, and header generation.
    """

    auth_type: AuthenticationType

    def __init__(self, config: AuthenticationConfig):
        """Initialize the auth provider.

        Args:
            config: The authentication configuration
        """
        self._config = config
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    @property
    def config(self) -> AuthenticationConfig:
        """Get the authentication configuration."""
        return self._config

    @property
    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self._access_token is not None

    @property
    def token_expired(self) -> bool:
        """Check if the access token has expired."""
        if self._token_expires_at is None:
            return False
        return datetime.utcnow() >= self._token_expires_at

    @abstractmethod
    async def authenticate(self) -> bool:
        """Perform authentication.

        Returns:
            True if authentication succeeded

        Raises:
            AuthenticationError: If authentication fails
        """
        pass

    @abstractmethod
    async def refresh(self) -> bool:
        """Refresh authentication credentials.

        Returns:
            True if refresh succeeded, False if not needed

        Raises:
            AuthenticationError: If refresh fails
        """
        pass

    @abstractmethod
    def get_auth_headers(self) -> dict[str, str]:
        """Get authentication headers for API requests.

        Returns:
            Dictionary of header name to value
        """
        pass

    @abstractmethod
    async def revoke(self) -> bool:
        """Revoke/invalidate current credentials.

        Returns:
            True if revocation succeeded
        """
        pass

    def get_credentials(self) -> dict[str, Any]:
        """Get current credentials (masked for security).

        Returns:
            Dictionary of credential info with secrets masked
        """
        return {
            "auth_type": self.auth_type.value,
            "is_authenticated": self.is_authenticated,
            "token_expired": self.token_expired,
            "expires_at": self._token_expires_at.isoformat() if self._token_expires_at else None,
        }

    async def ensure_authenticated(self) -> None:
        """Ensure valid authentication, refreshing if needed.

        Raises:
            AuthenticationError: If authentication cannot be established
        """
        if not self.is_authenticated:
            await self.authenticate()
        elif self.token_expired:
            await self.refresh()


class NoAuthProvider(AuthProvider):
    """Provider for integrations that don't require authentication."""

    auth_type = AuthenticationType.NONE

    async def authenticate(self) -> bool:
        """No authentication needed."""
        return True

    async def refresh(self) -> bool:
        """No refresh needed."""
        return False

    def get_auth_headers(self) -> dict[str, str]:
        """No auth headers needed."""
        return {}

    async def revoke(self) -> bool:
        """Nothing to revoke."""
        return True
