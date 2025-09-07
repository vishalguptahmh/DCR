"""
Mock identity provider for development and testing.

This provider implements the IdentityProvider interface with in-memory
storage for development and testing purposes.
"""

import uuid
import secrets
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, UTC

from src.auth_server.base import (
    IdentityProvider,
    ClientRegistrationError,
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
    GrantType,
)


class MockIdentityProvider(IdentityProvider):
    """
    Mock identity provider with in-memory storage.
    
    This provider is suitable for development and testing but should
    not be used in production environments.
    """
    
    def __init__(self, name: str, config: Dict[str, Any]):
        """
        Initialize the mock provider.
        
        Args:
            name: Provider name
            config: Provider configuration
        """
        super().__init__(name, config)
        self.supports_dcr = True
        
        # In-memory storage
        self._clients: Dict[str, ClientRegistrationResponse] = {}
        self._tokens: Dict[str, str] = {}  # token -> client_id mapping
        
        # Mock configuration - handle None URL
        provided_url = config.get("url")
        if provided_url is None or provided_url == "None":
            self.base_url = "https://mock-provider.example.com"
        else:
            self.base_url = provided_url
    
    async def register_client(
        self, 
        request: ClientRegistrationRequest
    ) -> ClientRegistrationResponse:
        """
        Register a new client with the mock provider.
        
        Args:
            request: Client registration request
            
        Returns:
            ClientRegistrationResponse: Generated client credentials and metadata
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"▶▶▶ MOCK PROVIDER: Starting client registration")
        logger.debug(f"Provider base URL: {self.base_url}")
        logger.debug(f"Request received: {request.model_dump_json(indent=2)}")
        
        # Generate client credentials
        client_id = f"client-{uuid.uuid4().hex[:8]}"
        client_secret = f"secret-{secrets.token_urlsafe(32)}"
        registration_access_token = f"reg-token-{secrets.token_urlsafe(32)}"
        
        logger.info(f"🎯 AUTH SERVER: Generated credentials:")
        logger.info(f"  - Client ID: {client_id}")
        logger.info(f"  - Client Secret: {client_secret[:10]}...")
        logger.info(f"  - Registration Token: {registration_access_token[:15]}...")
        
        # Create response
        logger.debug(f"Creating registration response...")
        
        # Prepare response data excluding problematic fields for client_credentials
        response_data = request.model_dump(exclude_none=True, exclude={"initial_access_token"})
        
        # For client_credentials grant, handle special cases
        if request.grant_types and GrantType.CLIENT_CREDENTIALS in request.grant_types:
            if len(request.grant_types) == 1:  # Only client_credentials
                # For pure client_credentials, remove redirect_uris and response_types if empty
                if not response_data.get("redirect_uris"):
                    response_data.pop("redirect_uris", None)
                if not response_data.get("response_types"):
                    response_data.pop("response_types", None)
        
        response = ClientRegistrationResponse(
            client_id=client_id,
            client_secret=client_secret,
            registration_access_token=registration_access_token,
            registration_client_uri=f"{self.base_url}/clients/{client_id}",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            **response_data
        )
        
        # Store client
        logger.debug(f"Storing client in memory...")
        self._clients[client_id] = response
        self._tokens[registration_access_token] = client_id
        
        logger.info(f"Client stored successfully. Total clients: {len(self._clients)}")
        logger.debug(f"Final response: {response.model_dump_json(indent=2)}")
        logger.info(f"◀◀◀ MOCK PROVIDER: Client registration completed successfully")
        
        return response
    
    async def get_client(
        self, 
        client_id: str, 
        registration_access_token: str
    ) -> ClientRegistrationResponse:
        """
        Retrieve client information.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            
        Returns:
            ClientRegistrationResponse: Current client metadata
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If token is invalid
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"▶▶▶ MOCK PROVIDER: Starting client retrieval")
        logger.info(f"Client ID: {client_id}")
        logger.info(f"Registration token: {registration_access_token[:15]}...")
        
        # Validate token
        logger.debug(f"Validating registration access token...")
        if registration_access_token not in self._tokens:
            logger.warning(f"Invalid registration access token provided")
            raise InvalidClientError("Invalid registration access token")
        logger.debug(f"Token validation passed ✓")
        
        # Check if token belongs to this client
        logger.debug(f"Checking token ownership...")
        stored_client_id = self._tokens[registration_access_token]
        if stored_client_id != client_id:
            logger.warning(f"Token belongs to different client: {stored_client_id} vs {client_id}")
            raise InvalidClientError("Registration access token does not match client")
        logger.debug(f"Token ownership verified ✓")
        
        # Check if client exists
        logger.debug(f"Checking if client exists in storage...")
        if client_id not in self._clients:
            logger.warning(f"Client {client_id} not found in storage")
            raise ClientNotFoundError(f"Client {client_id} not found")
        
        client_data = self._clients[client_id]
        logger.info(f"Client found successfully")
        logger.debug(f"Client data: {client_data.model_dump_json(indent=2)}")
        logger.info(f"◀◀◀ MOCK PROVIDER: Client retrieval completed successfully")
        
        return client_data
    
    async def update_client(
        self,
        client_id: str,
        registration_access_token: str,
        update_request: ClientUpdateRequest
    ) -> ClientRegistrationResponse:
        """
        Update client configuration.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            update_request: Fields to update
            
        Returns:
            ClientRegistrationResponse: Updated client metadata
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If token is invalid
        """
        # First get the current client (validates token and existence)
        current_client = await self.get_client(client_id, registration_access_token)
        
        # Apply updates
        update_data = update_request.model_dump(exclude_none=True)
        current_data = current_client.model_dump()
        current_data.update(update_data)
        
        # Create updated client
        updated_client = ClientRegistrationResponse(**current_data)
        
        # Store updated client
        self._clients[client_id] = updated_client
        
        return updated_client
    
    async def delete_client(
        self,
        client_id: str,
        registration_access_token: str
    ) -> bool:
        """
        Delete client registration.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            
        Returns:
            bool: True if deletion was successful
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If token is invalid
        """
        # First validate client exists and token is valid
        await self.get_client(client_id, registration_access_token)
        
        # Remove client and token
        del self._clients[client_id]
        del self._tokens[registration_access_token]
        
        return True
    
    async def validate_token(self, token: str) -> bool:
        """
        Validate a token.
        
        Args:
            token: Token to validate
            
        Returns:
            bool: True if token is valid
        """
        return token in self._tokens
    
    async def health_check(self) -> bool:
        """
        Check provider health.
        
        Returns:
            bool: True (mock provider is always healthy)
        """
        return True
    
    def get_supported_grant_types(self) -> list[str]:
        """
        Get supported grant types.
        
        Returns:
            list[str]: List of supported grant types
        """
        return [
            "authorization_code",
            "refresh_token",
            "client_credentials",
            "implicit",
            "password"
        ]
    
    def get_supported_response_types(self) -> list[str]:
        """
        Get supported response types.
        
        Returns:
            list[str]: List of supported response types
        """
        return [
            "code",
            "token",
            "id_token",
            "code token",
            "code id_token",
            "token id_token",
            "code token id_token"
        ]
    
    def get_supported_auth_methods(self) -> list[str]:
        """
        Get supported authentication methods.
        
        Returns:
            list[str]: List of supported auth methods
        """
        return [
            "client_secret_basic",
            "client_secret_post",
            "client_secret_jwt",
            "private_key_jwt",
            "none"
        ]
    
    # Additional mock-specific methods for testing
    def clear_all_clients(self) -> None:
        """Clear all registered clients (for testing)."""
        self._clients.clear()
        self._tokens.clear()
    
    def get_client_count(self) -> int:
        """Get number of registered clients (for testing)."""
        return len(self._clients)
    
    def get_all_client_ids(self) -> list[str]:
        """Get all client IDs (for testing)."""
        return list(self._clients.keys())
