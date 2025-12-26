"""API Key authentication provider.

This module provides authentication via API keys, supporting both
header-based and query parameter-based API key authentication.
"""

from enum import Enum
from typing import Optional

from ..base import AuthenticationError
from ..models import AuthenticationConfig, AuthenticationType
from .base import AuthProvider


class ApiKeyLocation(str, Enum):
    """Where the API key should be placed."""

    HEADER = "header"
    QUERY = "query"


class ApiKeyAuthProvider(AuthProvider):
    """Authentication provider for API key authentication.

    Supports API keys in headers or query parameters.
    """

    auth_type = AuthenticationType.API_KEY

    # Default header name for API key
    DEFAULT_HEADER_NAME = "X-API-Key"

    def __init__(
        self,
        config: AuthenticationConfig,
        key_name: Optional[str] = None,
        location: ApiKeyLocation = ApiKeyLocation.HEADER,
    ):
        """Initialize API key auth provider.

        Args:
            config: Authentication configuration containing the API key
            key_name: Name of the header/query param (default: X-API-Key)
            location: Where to place the API key (header or query)
        """
        super().__init__(config)
        self._key_name = key_name or self.DEFAULT_HEADER_NAME
        self._location = location
        self._api_key: Optional[str] = None

    @property
    def key_name(self) -> str:
        """Get the API key name (header/param name)."""
        return self._key_name

    @property
    def location(self) -> ApiKeyLocation:
        """Get the API key location."""
        return self._location

    async def authenticate(self) -> bool:
        """Load and validate the API key.

        Returns:
            True if API key is present

        Raises:
            AuthenticationError: If API key is missing
        """
        api_key = self._config.credentials.get("api_key")

        if not api_key:
            raise AuthenticationError(
                "API key not provided in credentials",
                code="MISSING_API_KEY",
            )

        self._api_key = api_key
        self._access_token = api_key  # For consistency with base class
        return True

    async def refresh(self) -> bool:
        """API keys don't need refresh."""
        return False

    def get_auth_headers(self) -> dict[str, str]:
        """Get API key header if using header location.

        Returns:
            Dictionary with API key header if using header auth
        """
        if self._location == ApiKeyLocation.HEADER and self._api_key:
            return {self._key_name: self._api_key}
        return {}

    def get_query_params(self) -> dict[str, str]:
        """Get API key query params if using query location.

        Returns:
            Dictionary with API key param if using query auth
        """
        if self._location == ApiKeyLocation.QUERY and self._api_key:
            return {self._key_name: self._api_key}
        return {}

    async def revoke(self) -> bool:
        """Clear the stored API key."""
        self._api_key = None
        self._access_token = None
        return True
