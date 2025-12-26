"""Basic authentication provider.

This module provides HTTP Basic Authentication support.
"""

import base64
from typing import Optional

from ..base import AuthenticationError
from ..models import AuthenticationConfig, AuthenticationType
from .base import AuthProvider


class BasicAuthProvider(AuthProvider):
    """Authentication provider for HTTP Basic Authentication.

    Uses username:password encoded in Base64 in the Authorization header.
    """

    auth_type = AuthenticationType.BASIC_AUTH

    def __init__(self, config: AuthenticationConfig):
        """Initialize basic auth provider.

        Args:
            config: Authentication configuration containing username and password
        """
        super().__init__(config)
        self._encoded_credentials: Optional[str] = None

    async def authenticate(self) -> bool:
        """Load and encode the basic auth credentials.

        Returns:
            True if credentials are valid

        Raises:
            AuthenticationError: If username or password is missing
        """
        username = self._config.credentials.get("username")
        password = self._config.credentials.get("password")

        if not username:
            raise AuthenticationError(
                "Username not provided in credentials",
                code="MISSING_USERNAME",
            )

        if password is None:
            raise AuthenticationError(
                "Password not provided in credentials",
                code="MISSING_PASSWORD",
            )

        # Encode credentials
        credentials = f"{username}:{password}"
        self._encoded_credentials = base64.b64encode(
            credentials.encode("utf-8")
        ).decode("utf-8")
        self._access_token = self._encoded_credentials  # For consistency
        return True

    async def refresh(self) -> bool:
        """Basic auth doesn't need refresh."""
        return False

    def get_auth_headers(self) -> dict[str, str]:
        """Get the Authorization header with Basic auth.

        Returns:
            Dictionary with Authorization header
        """
        if self._encoded_credentials:
            return {"Authorization": f"Basic {self._encoded_credentials}"}
        return {}

    async def revoke(self) -> bool:
        """Clear stored credentials."""
        self._encoded_credentials = None
        self._access_token = None
        return True
