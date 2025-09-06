"""
Base identity provider interface for Dynamic Client Registration.

This module defines the abstract base class that all identity providers
must implement to support DCR operations.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
)


class IdentityProvider(ABC):
    """
    Abstract base class for identity providers.
    
    All identity providers (Keycloak, Okta, etc.) must implement this interface
    to provide Dynamic Client Registration capabilities.
    """
    
    def __init__(self, name: str, config: Dict[str, Any]):
        """
        Initialize the identity provider.
        
        Args:
            name: Human-readable name of the provider
            config: Provider-specific configuration dictionary
        """
        self.name = name
        self.config = config
        self.supports_dcr = True
    
    @abstractmethod
    async def register_client(
        self, 
        request: ClientRegistrationRequest
    ) -> ClientRegistrationResponse:
        """
        Register a new OAuth 2.1/OIDC client with the identity provider.
        
        Args:
            request: Client registration request containing metadata
            
        Returns:
            ClientRegistrationResponse: Response with client credentials and metadata
            
        Raises:
            ClientRegistrationError: If registration fails
            InvalidRequestError: If request data is invalid
        """
        pass
    
    @abstractmethod
    async def get_client(
        self, 
        client_id: str, 
        registration_access_token: str
    ) -> ClientRegistrationResponse:
        """
        Retrieve client information using the registration access token.
        
        Args:
            client_id: The client identifier
            registration_access_token: Token for accessing client configuration
            
        Returns:
            ClientRegistrationResponse: Current client metadata and credentials
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If registration token is invalid
        """
        pass
    
    @abstractmethod
    async def update_client(
        self,
        client_id: str,
        registration_access_token: str,
        update_request: ClientUpdateRequest
    ) -> ClientRegistrationResponse:
        """
        Update client configuration.
        
        Args:
            client_id: The client identifier
            registration_access_token: Token for accessing client configuration
            update_request: Fields to update
            
        Returns:
            ClientRegistrationResponse: Updated client metadata and credentials
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If registration token is invalid
            InvalidRequestError: If update data is invalid
        """
        pass
    
    @abstractmethod
    async def delete_client(
        self,
        client_id: str,
        registration_access_token: str
    ) -> bool:
        """
        Delete a client registration.
        
        Args:
            client_id: The client identifier
            registration_access_token: Token for accessing client configuration
            
        Returns:
            bool: True if deletion was successful
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If registration token is invalid
        """
        pass
    
    @abstractmethod
    async def validate_token(self, token: str) -> bool:
        """
        Validate an access token (initial access token or registration token).
        
        Args:
            token: Token to validate
            
        Returns:
            bool: True if token is valid
        """
        pass
    
    async def health_check(self) -> bool:
        """
        Check if the provider is healthy and reachable.
        
        Returns:
            bool: True if provider is healthy
        """
        # Default implementation - can be overridden by specific providers
        return True
    
    def get_supported_grant_types(self) -> list[str]:
        """
        Get list of grant types supported by this provider.
        
        Returns:
            list[str]: List of supported grant type strings
        """
        # Default OAuth 2.1 grant types - can be overridden
        return [
            "authorization_code",
            "refresh_token",
            "client_credentials"
        ]
    
    def get_supported_response_types(self) -> list[str]:
        """
        Get list of response types supported by this provider.
        
        Returns:
            list[str]: List of supported response type strings
        """
        # Default OAuth 2.1 response types - can be overridden
        return [
            "code",
            "token",
            "id_token"
        ]
    
    def get_supported_auth_methods(self) -> list[str]:
        """
        Get list of token endpoint auth methods supported by this provider.
        
        Returns:
            list[str]: List of supported auth method strings
        """
        # Default auth methods - can be overridden
        return [
            "client_secret_basic",
            "client_secret_post",
            "client_secret_jwt",
            "private_key_jwt"
        ]


class ClientRegistrationError(Exception):
    """Base exception for client registration errors."""
    
    def __init__(self, message: str, error_code: str = "server_error"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class InvalidRequestError(ClientRegistrationError):
    """Exception for invalid request data."""
    
    def __init__(self, message: str):
        super().__init__(message, "invalid_request")


class InvalidClientError(ClientRegistrationError):
    """Exception for invalid client or authentication errors."""
    
    def __init__(self, message: str):
        super().__init__(message, "invalid_client")


class ClientNotFoundError(ClientRegistrationError):
    """Exception when a client is not found."""
    
    def __init__(self, message: str):
        super().__init__(message, "client_not_found")
