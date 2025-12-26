"""OAuth 2.0 authentication providers.

This module provides OAuth 2.0 authentication support including:
- Client Credentials flow
- Authorization Code flow
- PKCE flow
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx

from ..base import AuthenticationError
from ..models import AuthenticationConfig, AuthenticationType
from .base import AuthProvider


class OAuth2ClientCredentialsProvider(AuthProvider):
    """OAuth 2.0 Client Credentials flow provider.

    Used for server-to-server authentication where no user context is needed.
    """

    auth_type = AuthenticationType.OAUTH2_CLIENT_CREDENTIALS

    def __init__(
        self,
        config: AuthenticationConfig,
        timeout: float = 30.0,
    ):
        """Initialize OAuth2 client credentials provider.

        Args:
            config: Authentication configuration
            timeout: HTTP request timeout in seconds
        """
        super().__init__(config)
        self._timeout = timeout

    async def authenticate(self) -> bool:
        """Obtain access token using client credentials.

        Returns:
            True if token obtained successfully

        Raises:
            AuthenticationError: If authentication fails
        """
        client_id = self._config.credentials.get("client_id")
        client_secret = self._config.credentials.get("client_secret")
        token_url = self._config.token_url

        if not client_id:
            raise AuthenticationError(
                "client_id not provided",
                code="MISSING_CLIENT_ID",
            )
        if not client_secret:
            raise AuthenticationError(
                "client_secret not provided",
                code="MISSING_CLIENT_SECRET",
            )
        if not token_url:
            raise AuthenticationError(
                "token_url not provided",
                code="MISSING_TOKEN_URL",
            )

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "scope": " ".join(self._config.scopes) if self._config.scopes else "",
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                raise AuthenticationError(
                    f"OAuth2 token request failed: {e.response.status_code}",
                    code="TOKEN_REQUEST_FAILED",
                    details={"status_code": e.response.status_code},
                )
            except httpx.RequestError as e:
                raise AuthenticationError(
                    f"OAuth2 token request error: {str(e)}",
                    code="TOKEN_REQUEST_ERROR",
                )

            token_data = response.json()
            self._process_token_response(token_data)
            return True

    def _process_token_response(self, token_data: dict[str, Any]) -> None:
        """Process the token response.

        Args:
            token_data: Token response from OAuth2 server
        """
        self._access_token = token_data.get("access_token")

        # Handle token expiration
        expires_in = token_data.get("expires_in")
        if expires_in:
            self._token_expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))

        # Store refresh token if provided
        refresh_token = token_data.get("refresh_token")
        if refresh_token:
            self._config.refresh_token = refresh_token

    async def refresh(self) -> bool:
        """Refresh the access token.

        Returns:
            True if refresh succeeded

        Raises:
            AuthenticationError: If refresh fails
        """
        # Client credentials flow typically doesn't use refresh tokens
        # Just re-authenticate
        if self.token_expired:
            await self.authenticate()
            return True
        return False

    def get_auth_headers(self) -> dict[str, str]:
        """Get the Authorization header with Bearer token.

        Returns:
            Dictionary with Authorization header
        """
        if self._access_token:
            return {"Authorization": f"Bearer {self._access_token}"}
        return {}

    async def revoke(self) -> bool:
        """Revoke the access token."""
        # Implement token revocation if the OAuth2 server supports it
        self._access_token = None
        self._token_expires_at = None
        return True


class OAuth2AuthorizationCodeProvider(AuthProvider):
    """OAuth 2.0 Authorization Code flow provider.

    Used for user-context authentication where the user must authorize access.
    """

    auth_type = AuthenticationType.OAUTH2_AUTHORIZATION_CODE

    def __init__(
        self,
        config: AuthenticationConfig,
        redirect_uri: str,
        timeout: float = 30.0,
    ):
        """Initialize OAuth2 authorization code provider.

        Args:
            config: Authentication configuration
            redirect_uri: OAuth2 redirect URI
            timeout: HTTP request timeout in seconds
        """
        super().__init__(config)
        self._redirect_uri = redirect_uri
        self._timeout = timeout
        self._state: Optional[str] = None

    def generate_authorization_url(self, state: Optional[str] = None) -> str:
        """Generate the authorization URL for user consent.

        Args:
            state: Optional state parameter for CSRF protection

        Returns:
            Authorization URL to redirect user to
        """
        if not self._config.authorization_url:
            raise AuthenticationError(
                "authorization_url not configured",
                code="MISSING_AUTH_URL",
            )

        client_id = self._config.credentials.get("client_id")
        if not client_id:
            raise AuthenticationError(
                "client_id not provided",
                code="MISSING_CLIENT_ID",
            )

        self._state = state or secrets.token_urlsafe(32)

        params = {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": self._redirect_uri,
            "state": self._state,
        }

        if self._config.scopes:
            params["scope"] = " ".join(self._config.scopes)

        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self._config.authorization_url}?{query}"

    async def authenticate(self) -> bool:
        """Exchange authorization code for tokens.

        The authorization code must be set in credentials['code'].

        Returns:
            True if token obtained successfully

        Raises:
            AuthenticationError: If authentication fails
        """
        code = self._config.credentials.get("code")
        if not code:
            raise AuthenticationError(
                "Authorization code not provided. Use generate_authorization_url() first.",
                code="MISSING_AUTH_CODE",
            )

        return await self._exchange_code(code)

    async def _exchange_code(self, code: str) -> bool:
        """Exchange authorization code for tokens.

        Args:
            code: The authorization code

        Returns:
            True if successful
        """
        client_id = self._config.credentials.get("client_id")
        client_secret = self._config.credentials.get("client_secret")
        token_url = self._config.token_url

        if not token_url:
            raise AuthenticationError(
                "token_url not provided",
                code="MISSING_TOKEN_URL",
            )

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": self._redirect_uri,
                        "client_id": client_id,
                        "client_secret": client_secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                raise AuthenticationError(
                    f"OAuth2 token exchange failed: {e.response.status_code}",
                    code="TOKEN_EXCHANGE_FAILED",
                )
            except httpx.RequestError as e:
                raise AuthenticationError(
                    f"OAuth2 token exchange error: {str(e)}",
                    code="TOKEN_EXCHANGE_ERROR",
                )

            token_data = response.json()
            self._process_token_response(token_data)
            return True

    def _process_token_response(self, token_data: dict[str, Any]) -> None:
        """Process the token response."""
        self._access_token = token_data.get("access_token")

        expires_in = token_data.get("expires_in")
        if expires_in:
            self._token_expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))

        refresh_token = token_data.get("refresh_token")
        if refresh_token:
            self._config.refresh_token = refresh_token

    async def refresh(self) -> bool:
        """Refresh the access token using refresh token.

        Returns:
            True if refresh succeeded

        Raises:
            AuthenticationError: If refresh fails
        """
        if not self._config.refresh_token:
            raise AuthenticationError(
                "No refresh token available",
                code="NO_REFRESH_TOKEN",
            )

        client_id = self._config.credentials.get("client_id")
        client_secret = self._config.credentials.get("client_secret")
        token_url = self._config.token_url

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": self._config.refresh_token,
                        "client_id": client_id,
                        "client_secret": client_secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                raise AuthenticationError(
                    f"Token refresh failed: {e.response.status_code}",
                    code="REFRESH_FAILED",
                )

            token_data = response.json()
            self._process_token_response(token_data)
            return True

    def get_auth_headers(self) -> dict[str, str]:
        """Get the Authorization header."""
        if self._access_token:
            return {"Authorization": f"Bearer {self._access_token}"}
        return {}

    async def revoke(self) -> bool:
        """Revoke tokens."""
        self._access_token = None
        self._token_expires_at = None
        self._config.refresh_token = None
        return True


class OAuth2PKCEProvider(OAuth2AuthorizationCodeProvider):
    """OAuth 2.0 Authorization Code with PKCE flow provider.

    Enhanced security for public clients (SPAs, mobile apps, etc.)
    """

    auth_type = AuthenticationType.OAUTH2_PKCE

    def __init__(
        self,
        config: AuthenticationConfig,
        redirect_uri: str,
        timeout: float = 30.0,
    ):
        """Initialize OAuth2 PKCE provider."""
        super().__init__(config, redirect_uri, timeout)
        self._code_verifier: Optional[str] = None
        self._code_challenge: Optional[str] = None

    def generate_authorization_url(self, state: Optional[str] = None) -> str:
        """Generate authorization URL with PKCE challenge.

        Args:
            state: Optional state parameter

        Returns:
            Authorization URL with PKCE challenge
        """
        # Generate code verifier
        self._code_verifier = secrets.token_urlsafe(64)[:128]

        # Generate code challenge (S256)
        challenge_bytes = hashlib.sha256(
            self._code_verifier.encode("ascii")
        ).digest()
        import base64

        self._code_challenge = (
            base64.urlsafe_b64encode(challenge_bytes)
            .decode("ascii")
            .rstrip("=")
        )

        # Build base URL
        if not self._config.authorization_url:
            raise AuthenticationError(
                "authorization_url not configured",
                code="MISSING_AUTH_URL",
            )

        client_id = self._config.credentials.get("client_id")
        if not client_id:
            raise AuthenticationError(
                "client_id not provided",
                code="MISSING_CLIENT_ID",
            )

        self._state = state or secrets.token_urlsafe(32)

        params = {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": self._redirect_uri,
            "state": self._state,
            "code_challenge": self._code_challenge,
            "code_challenge_method": "S256",
        }

        if self._config.scopes:
            params["scope"] = " ".join(self._config.scopes)

        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self._config.authorization_url}?{query}"

    async def _exchange_code(self, code: str) -> bool:
        """Exchange authorization code with PKCE verifier.

        Args:
            code: The authorization code

        Returns:
            True if successful
        """
        if not self._code_verifier:
            raise AuthenticationError(
                "Code verifier not found. Use generate_authorization_url() first.",
                code="MISSING_CODE_VERIFIER",
            )

        client_id = self._config.credentials.get("client_id")
        token_url = self._config.token_url

        if not token_url:
            raise AuthenticationError(
                "token_url not provided",
                code="MISSING_TOKEN_URL",
            )

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    token_url,
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": self._redirect_uri,
                        "client_id": client_id,
                        "code_verifier": self._code_verifier,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                raise AuthenticationError(
                    f"PKCE token exchange failed: {e.response.status_code}",
                    code="PKCE_TOKEN_EXCHANGE_FAILED",
                )

            token_data = response.json()
            self._process_token_response(token_data)

            # Clear PKCE values after successful exchange
            self._code_verifier = None
            self._code_challenge = None

            return True
