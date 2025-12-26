"""Bearer token authentication provider.

This module provides Bearer token authentication support.
"""

from typing import Optional

from ..base import AuthenticationError
from ..models import AuthenticationConfig, AuthenticationType
from .base import AuthProvider


class BearerTokenAuthProvider(AuthProvider):
    """Authentication provider for Bearer token authentication.

    Uses a static bearer token in the Authorization header.
    """

    auth_type = AuthenticationType.BEARER_TOKEN

    def __init__(
        self,
        config: AuthenticationConfig,
        token_prefix: str = "Bearer",
    ):
        """Initialize bearer token auth provider.

        Args:
            config: Authentication configuration containing the token
            token_prefix: Prefix for the token (default: Bearer)
        """
        super().__init__(config)
        self._token_prefix = token_prefix
        self._token: Optional[str] = None

    @property
    def token_prefix(self) -> str:
        """Get the token prefix."""
        return self._token_prefix

    async def authenticate(self) -> bool:
        """Load the bearer token.

        Returns:
            True if token is present

        Raises:
            AuthenticationError: If token is missing
        """
        token = self._config.credentials.get("token") or self._config.credentials.get(
            "access_token"
        )

        if not token:
            raise AuthenticationError(
                "Bearer token not provided in credentials",
                code="MISSING_TOKEN",
            )

        self._token = token
        self._access_token = token
        return True

    async def refresh(self) -> bool:
        """Static bearer tokens don't need refresh."""
        return False

    def get_auth_headers(self) -> dict[str, str]:
        """Get the Authorization header with Bearer token.

        Returns:
            Dictionary with Authorization header
        """
        if self._token:
            return {"Authorization": f"{self._token_prefix} {self._token}"}
        return {}

    async def revoke(self) -> bool:
        """Clear the stored token."""
        self._token = None
        self._access_token = None
        return True
