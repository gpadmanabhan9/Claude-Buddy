"""Authentication module for integrations.

This module provides authentication providers for various auth methods
and credential storage capabilities.
"""

from .api_key import ApiKeyAuthProvider, ApiKeyLocation
from .base import AuthProvider, NoAuthProvider
from .basic import BasicAuthProvider
from .bearer import BearerTokenAuthProvider
from .credentials import (
    CredentialAccessDeniedError,
    CredentialEntry,
    CredentialNotFoundError,
    CredentialStore,
    InMemoryCredentialStore,
)
from .factory import AuthProviderFactory
from .oauth import (
    OAuth2AuthorizationCodeProvider,
    OAuth2ClientCredentialsProvider,
    OAuth2PKCEProvider,
)

__all__ = [
    # Base
    "AuthProvider",
    "NoAuthProvider",
    # Factory
    "AuthProviderFactory",
    # Providers
    "ApiKeyAuthProvider",
    "ApiKeyLocation",
    "BasicAuthProvider",
    "BearerTokenAuthProvider",
    "OAuth2ClientCredentialsProvider",
    "OAuth2AuthorizationCodeProvider",
    "OAuth2PKCEProvider",
    # Credential storage
    "CredentialStore",
    "CredentialEntry",
    "CredentialNotFoundError",
    "CredentialAccessDeniedError",
    "InMemoryCredentialStore",
]
