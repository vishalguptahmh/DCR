"""
Dynamic Client Registration service implementation.

This module provides the core service for managing OAuth 2.1/OIDC client
registrations following RFC 7591 specifications.
"""

from typing import Optional, Dict, Any
import logging

from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
    GrantType,
    ResponseType,
)
from src.auth_server.base import (
    IdentityProvider,
    ClientRegistrationError,
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)

logger = logging.getLogger(__name__)


class ClientRegistrationService:
    """
    Service for managing Dynamic Client Registration operations.
    
    This service acts as a facade over identity providers and implements
    the business logic for client registration, updates, and management.
    """
    
    def __init__(self, provider: IdentityProvider):
        """
        Initialize the registration service.
        
        Args:
            provider: Identity provider instance to use for DCR operations
        """
        self.provider = provider
        logger.info(f"Initialized ClientRegistrationService with provider: {provider.name}")
    
    async def register_client(
        self, 
        request: ClientRegistrationRequest
    ) -> ClientRegistrationResponse:
        """
        Register a new OAuth 2.1/OIDC client.
        
        Args:
            request: Client registration request
            
        Returns:
            ClientRegistrationResponse: Registered client details
            
        Raises:
            ClientRegistrationError: If registration fails
            InvalidRequestError: If request data is invalid
        """
        logger.info(f"*** REGISTRATION SERVICE: Starting client registration ***")
        logger.info(f"Client name: {request.client_name or 'Unnamed'}")
        logger.debug(f"Registration request details: {request.model_dump_json(indent=2)}")
        
        # Check if provider supports DCR
        logger.debug(f"Checking provider DCR support: {self.provider.name}")
        if not self.provider.supports_dcr:
            logger.error(f"Provider {self.provider.name} does not support Dynamic Client Registration")
            raise ClientRegistrationError(
                f"Provider {self.provider.name} does not support Dynamic Client Registration"
            )
        logger.debug(f"Provider {self.provider.name} supports DCR ✓")
        
        # Validate the registration request
        logger.debug(f"Validating registration request...")
        self.validate_registration_request(request)
        logger.debug(f"Request validation passed ✓")
        
        try:
            # Delegate to provider
            logger.info(f"🔄 REGISTRATION SERVICE: Delegating to {self.provider.name} for credential generation...")
            response = await self.provider.register_client(request)
            
            logger.info(f"✅ REGISTRATION SERVICE: {self.provider.name} completed registration for client: {response.client_id}")
            logger.debug(f"Registration response: {response.model_dump_json(indent=2)}")
            logger.info(f"*** REGISTRATION SERVICE: Client registration completed successfully ***")
            return response
            
        except Exception as e:
            logger.error(f"Failed to register client: {e}", exc_info=True)
            logger.info(f"*** REGISTRATION SERVICE: Client registration failed ***")
            if isinstance(e, ClientRegistrationError):
                raise
            raise ClientRegistrationError(f"Registration failed: {str(e)}")
    
    async def get_client(
        self, 
        client_id: str, 
        registration_access_token: str
    ) -> ClientRegistrationResponse:
        """
        Retrieve client configuration.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            
        Returns:
            ClientRegistrationResponse: Current client configuration
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If token is invalid
        """
        logger.info(f"Retrieving client: {client_id}")
        
        try:
            response = await self.provider.get_client(client_id, registration_access_token)
            logger.info(f"Successfully retrieved client: {client_id}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to retrieve client {client_id}: {e}")
            if isinstance(e, (ClientNotFoundError, InvalidClientError)):
                raise
            raise ClientRegistrationError(f"Failed to retrieve client: {str(e)}")
    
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
            ClientRegistrationResponse: Updated client configuration
            
        Raises:
            ClientNotFoundError: If client doesn't exist
            InvalidClientError: If token is invalid
            InvalidRequestError: If update data is invalid
        """
        logger.info(f"Updating client: {client_id}")
        
        # Validate the update request
        self.validate_update_request(update_request)
        
        try:
            response = await self.provider.update_client(
                client_id, registration_access_token, update_request
            )
            
            logger.info(f"Successfully updated client: {client_id}")
            return response
            
        except Exception as e:
            logger.error(f"Failed to update client {client_id}: {e}")
            if isinstance(e, (ClientNotFoundError, InvalidClientError, InvalidRequestError)):
                raise
            raise ClientRegistrationError(f"Failed to update client: {str(e)}")
    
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
        logger.info(f"Deleting client: {client_id}")
        
        try:
            result = await self.provider.delete_client(client_id, registration_access_token)
            
            if result:
                logger.info(f"Successfully deleted client: {client_id}")
            else:
                logger.warning(f"Client deletion returned False: {client_id}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to delete client {client_id}: {e}")
            if isinstance(e, (ClientNotFoundError, InvalidClientError)):
                raise
            raise ClientRegistrationError(f"Failed to delete client: {str(e)}")
    
    def validate_registration_request(self, request: ClientRegistrationRequest) -> None:
        """
        Validate a client registration request.
        
        Args:
            request: Registration request to validate
            
        Raises:
            InvalidRequestError: If request is invalid
        """
        # Check redirect URIs for flows that require them
        # Use actual values, not defaults for validation
        grant_types = request.grant_types if request.grant_types is not None else [GrantType.AUTHORIZATION_CODE]
        response_types = request.response_types if request.response_types is not None else [ResponseType.CODE]
        
        requires_redirect_uris = self._requires_redirect_uris(grant_types, response_types)
        
        if requires_redirect_uris and (not request.redirect_uris or len(request.redirect_uris) == 0):
            raise InvalidRequestError(
                "Request validation failed: redirect_uris required for authorization_code and implicit grants"
            )
        
        # Validate grant type and response type compatibility
        self._validate_grant_response_compatibility(grant_types, response_types)
        
        # Validate redirect URIs format if provided
        if request.redirect_uris:
            for uri in request.redirect_uris:
                if not str(uri).strip():
                    raise InvalidRequestError("redirect_uris cannot contain empty URIs")
    
    def validate_update_request(self, request: ClientUpdateRequest) -> None:
        """
        Validate a client update request.
        
        Args:
            request: Update request to validate
            
        Raises:
            InvalidRequestError: If request is invalid
        """
        # Similar validation as registration but for partial updates
        if request.grant_types is not None and request.response_types is not None:
            self._validate_grant_response_compatibility(
                request.grant_types,
                request.response_types
            )
        
        # Validate redirect URIs if being updated
        if request.redirect_uris is not None:
            for uri in request.redirect_uris:
                if not str(uri).strip():
                    raise InvalidRequestError("redirect_uris cannot contain empty URIs")
    
    def _requires_redirect_uris(
        self, 
        grant_types: list[GrantType], 
        response_types: list[ResponseType]
    ) -> bool:
        """
        Check if the given grant types and response types require redirect URIs.
        
        Args:
            grant_types: List of grant types
            response_types: List of response types
            
        Returns:
            bool: True if redirect URIs are required
        """
        redirect_requiring_grants = {
            GrantType.AUTHORIZATION_CODE,
            GrantType.IMPLICIT
        }
        
        redirect_requiring_responses = {
            ResponseType.CODE,
            ResponseType.TOKEN,
            ResponseType.ID_TOKEN,
            ResponseType.CODE_TOKEN,
            ResponseType.CODE_ID_TOKEN,
            ResponseType.TOKEN_ID_TOKEN,
            ResponseType.CODE_TOKEN_ID_TOKEN
        }
        
        has_redirect_grant = any(grant in redirect_requiring_grants for grant in grant_types)
        has_redirect_response = any(resp in redirect_requiring_responses for resp in response_types)
        
        return has_redirect_grant or has_redirect_response
    
    def _validate_grant_response_compatibility(
        self, 
        grant_types: list[GrantType], 
        response_types: list[ResponseType]
    ) -> None:
        """
        Validate that grant types and response types are compatible.
        
        Args:
            grant_types: List of grant types
            response_types: List of response types
            
        Raises:
            InvalidRequestError: If combinations are incompatible
        """
        # Define valid combinations
        valid_combinations = {
            GrantType.AUTHORIZATION_CODE: {ResponseType.CODE},
            GrantType.IMPLICIT: {
                ResponseType.TOKEN, 
                ResponseType.ID_TOKEN,
                ResponseType.TOKEN_ID_TOKEN
            },
        }
        
        # Grant types that don't require response types (auxiliary grants)
        auxiliary_grants = {
            GrantType.REFRESH_TOKEN,  # Used with authorization_code
            GrantType.JWT_BEARER,
            GrantType.SAML2_BEARER
        }
        
        # Grant types that are incompatible with redirect-based response types
        non_redirect_grants = {
            GrantType.CLIENT_CREDENTIALS,
            GrantType.PASSWORD,
        }
        
        # Check if we have at least one valid primary grant type for the response types
        primary_grants = [g for g in grant_types if g not in auxiliary_grants]
        
        if primary_grants:
            # Validate primary grants
            for grant_type in primary_grants:
                if grant_type in valid_combinations:
                    valid_responses = valid_combinations[grant_type]
                    
                    # Check if any response type is valid for this grant
                    if not any(resp in valid_responses for resp in response_types):
                        raise InvalidRequestError(
                            f"Grant type {grant_type} is incompatible with "
                            f"response types {response_types}"
                        )
                elif grant_type in non_redirect_grants:
                    # These grants shouldn't have redirect-based response types
                    redirect_response_types = {
                        ResponseType.CODE,
                        ResponseType.TOKEN,
                        ResponseType.ID_TOKEN,
                        ResponseType.CODE_TOKEN,
                        ResponseType.CODE_ID_TOKEN,
                        ResponseType.TOKEN_ID_TOKEN,
                        ResponseType.CODE_TOKEN_ID_TOKEN
                    }
                    
                    if any(resp in redirect_response_types for resp in response_types):
                        raise InvalidRequestError(
                            f"Grant type {grant_type} is incompatible with "
                            f"response types {response_types}"
                        )
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on the registration service and provider.
        
        Returns:
            Dict[str, Any]: Health status information
        """
        try:
            provider_healthy = await self.provider.health_check()
            
            return {
                "service": "healthy",
                "provider": {
                    "name": self.provider.name,
                    "healthy": provider_healthy,
                    "supports_dcr": self.provider.supports_dcr
                }
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "service": "unhealthy",
                "error": str(e),
                "provider": {
                    "name": self.provider.name,
                    "healthy": False
                }
            }
