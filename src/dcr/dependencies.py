"""
FastAPI dependencies for dependency injection.

This module provides all the dependencies used throughout the FastAPI
application for services, providers, and configurations.
"""

from typing import Dict, Any
from functools import lru_cache

from src.dcr.client.registration import ClientRegistrationService
from src.dcr.providers.base import IdentityProvider
from src.dcr.providers.mock import MockIdentityProvider
from src.dcr.config import get_settings, get_provider_config


@lru_cache()
def get_identity_provider() -> IdentityProvider:
    """
    Get the configured identity provider instance.
    
    This function creates and caches the identity provider based on the
    configuration settings.
    
    Returns:
        IdentityProvider: Configured identity provider instance
    """
    settings = get_settings()
    provider_config = get_provider_config(settings)
    
    provider_type = provider_config["type"]
    
    if provider_type == "mock":
        return MockIdentityProvider("mock-provider", provider_config)
    elif provider_type == "keycloak":
        # Import here to avoid circular imports
        from src.dcr.providers.keycloak import KeycloakIdentityProvider
        return KeycloakIdentityProvider("keycloak", provider_config)
    elif provider_type == "okta":
        # Import here to avoid circular imports  
        from src.dcr.providers.okta import OktaIdentityProvider
        return OktaIdentityProvider("okta", provider_config)
    else:
        raise ValueError(f"Unsupported provider type: {provider_type}")


@lru_cache()
def get_registration_service() -> ClientRegistrationService:
    """
    Get the client registration service instance.
    
    This function creates and caches the registration service with the
    configured identity provider.
    
    Returns:
        ClientRegistrationService: Registration service instance
    """
    provider = get_identity_provider()
    return ClientRegistrationService(provider=provider)


def get_current_settings():
    """
    Get current application settings.
    
    This dependency can be used in FastAPI routes to access configuration.
    
    Returns:
        Settings: Current application settings
    """
    return get_settings()
