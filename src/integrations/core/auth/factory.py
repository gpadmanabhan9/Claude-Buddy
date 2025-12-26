"""Authentication provider factory.

This module provides a factory for creating authentication providers
based on the authentication type.
"""

from typing import Any, Optional

from ..models import AuthenticationConfig, AuthenticationType
from .api_key import ApiKeyAuthProvider, ApiKeyLocation
from .base import AuthProvider, NoAuthProvider
from .basic import BasicAuthProvider
from .bearer import BearerTokenAuthProvider
from .oauth import (
    OAuth2AuthorizationCodeProvider,
    OAuth2ClientCredentialsProvider,
    OAuth2PKCEProvider,
)


class AuthProviderFactory:
    """Factory for creating authentication providers."""

    @staticmethod
    def create(
        config: AuthenticationConfig,
        **kwargs: Any,
    ) -> AuthProvider:
        """Create an authentication provider based on config.

        Args:
            config: The authentication configuration
            **kwargs: Additional provider-specific arguments

        Returns:
            The appropriate authentication provider

        Raises:
            ValueError: If auth type is not supported
        """
        auth_type = config.auth_type

        if auth_type == AuthenticationType.NONE:
            return NoAuthProvider(config)

        elif auth_type == AuthenticationType.API_KEY:
            key_name = kwargs.get("key_name")
            location = kwargs.get("location", ApiKeyLocation.HEADER)
            return ApiKeyAuthProvider(config, key_name=key_name, location=location)

        elif auth_type == AuthenticationType.BASIC_AUTH:
            return BasicAuthProvider(config)

        elif auth_type == AuthenticationType.BEARER_TOKEN:
            token_prefix = kwargs.get("token_prefix", "Bearer")
            return BearerTokenAuthProvider(config, token_prefix=token_prefix)

        elif auth_type == AuthenticationType.OAUTH2_CLIENT_CREDENTIALS:
            timeout = kwargs.get("timeout", 30.0)
            return OAuth2ClientCredentialsProvider(config, timeout=timeout)

        elif auth_type == AuthenticationType.OAUTH2_AUTHORIZATION_CODE:
            redirect_uri = kwargs.get("redirect_uri")
            if not redirect_uri:
                raise ValueError("redirect_uri is required for OAuth2 Authorization Code flow")
            timeout = kwargs.get("timeout", 30.0)
            return OAuth2AuthorizationCodeProvider(
                config, redirect_uri=redirect_uri, timeout=timeout
            )

        elif auth_type == AuthenticationType.OAUTH2_PKCE:
            redirect_uri = kwargs.get("redirect_uri")
            if not redirect_uri:
                raise ValueError("redirect_uri is required for OAuth2 PKCE flow")
            timeout = kwargs.get("timeout", 30.0)
            return OAuth2PKCEProvider(config, redirect_uri=redirect_uri, timeout=timeout)

        elif auth_type == AuthenticationType.MTLS:
            raise NotImplementedError("mTLS authentication is not yet implemented")

        elif auth_type == AuthenticationType.CUSTOM:
            # Custom auth requires a custom provider to be passed
            custom_provider = kwargs.get("custom_provider")
            if not custom_provider:
                raise ValueError("custom_provider is required for custom authentication")
            return custom_provider

        else:
            raise ValueError(f"Unsupported authentication type: {auth_type}")

    @staticmethod
    def get_required_credentials(auth_type: AuthenticationType) -> list[str]:
        """Get the required credential fields for an auth type.

        Args:
            auth_type: The authentication type

        Returns:
            List of required credential field names
        """
        requirements: dict[AuthenticationType, list[str]] = {
            AuthenticationType.NONE: [],
            AuthenticationType.API_KEY: ["api_key"],
            AuthenticationType.BASIC_AUTH: ["username", "password"],
            AuthenticationType.BEARER_TOKEN: ["token"],
            AuthenticationType.OAUTH2_CLIENT_CREDENTIALS: ["client_id", "client_secret"],
            AuthenticationType.OAUTH2_AUTHORIZATION_CODE: ["client_id", "client_secret"],
            AuthenticationType.OAUTH2_PKCE: ["client_id"],
            AuthenticationType.MTLS: ["certificate", "private_key"],
            AuthenticationType.CUSTOM: [],
        }
        return requirements.get(auth_type, [])

    @staticmethod
    def get_optional_credentials(auth_type: AuthenticationType) -> list[str]:
        """Get the optional credential fields for an auth type.

        Args:
            auth_type: The authentication type

        Returns:
            List of optional credential field names
        """
        optionals: dict[AuthenticationType, list[str]] = {
            AuthenticationType.OAUTH2_CLIENT_CREDENTIALS: ["scope"],
            AuthenticationType.OAUTH2_AUTHORIZATION_CODE: ["scope", "code"],
            AuthenticationType.OAUTH2_PKCE: ["scope", "code"],
        }
        return optionals.get(auth_type, [])
