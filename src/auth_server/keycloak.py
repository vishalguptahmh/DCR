"""
Keycloak identity provider implementation.

This provider integrates with Keycloak's Admin API and OpenID Connect 
Dynamic Client Registration to support RFC 7591.
"""

import aiohttp
import json
import logging
from typing import Dict, Any, Optional
from urllib.parse import urljoin
from src.auth_server.base import IdentityProvider, ClientRegistrationError
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
)

logger = logging.getLogger(__name__)


class KeycloakIdentityProvider(IdentityProvider):
    """
    Keycloak identity provider implementation using OpenID Connect Dynamic Client Registration.
    
    This provider integrates with Keycloak's OIDC DCR endpoint to support
    client registration and management according to RFC 7591.
    """
    
    def __init__(self, name: str, config: Dict[str, Any]):
        """
        Initialize the Keycloak provider.
        
        Args:
            name: Provider name
            config: Provider configuration including:
                - base_url: Keycloak server URL (e.g., http://localhost:8080)
                - realm: Keycloak realm name (e.g., MyRealm)
                - initial_access_token: Optional initial access token for registration
        """
        super().__init__(name, config)
        self.supports_dcr = True
        
        # Import here to avoid circular imports
        from src.shared.config import get_settings
        settings = get_settings()
        
        # Use centralized configuration for all URLs
        self.base_url = settings.keycloak_base_url.rstrip('/')
        self.realm = settings.keycloak_realm
        self.initial_access_token = config.get("initial_access_token") or settings.keycloak_initial_access_token
        
        # All endpoints derived from centralized config
        self.realm_url = settings.keycloak_realm_url
        self.registration_endpoint = settings.keycloak_registration_endpoint
        self.token_endpoint = settings.keycloak_token_endpoint
        self.jwks_uri = settings.keycloak_jwks_uri
        self.userinfo_endpoint = settings.keycloak_userinfo_endpoint
        self.introspection_endpoint = settings.keycloak_introspection_endpoint
        self.well_known_endpoint = settings.keycloak_well_known_endpoint
        self.admin_base_url = settings.keycloak_admin_base_url
        
        logger.info(f"Initialized Keycloak provider for realm '{self.realm}' at {self.base_url}")
        logger.debug(f"Registration endpoint: {self.registration_endpoint}")
        logger.debug(f"Token endpoint: {self.token_endpoint}")
    
    async def register_client(
        self, 
        request: ClientRegistrationRequest
    ) -> ClientRegistrationResponse:
        """
        Register a new client with Keycloak using OpenID Connect Dynamic Client Registration.
        
        Args:
            request: Client registration request
            
        Returns:
            ClientRegistrationResponse: Generated client credentials and metadata
            
        Raises:
            ClientRegistrationError: If registration fails
        """
        try:
            # Use the model's serialization to handle URL types properly
            request_data = request.model_dump(exclude_none=True)
            
            # Build registration payload according to RFC 7591, excluding null/empty values
            payload = {}
            
            # Add required fields only if they have values
            if request_data.get("client_name"):
                payload["client_name"] = request_data["client_name"]
            
            if request_data.get("redirect_uris"):
                payload["redirect_uris"] = request_data["redirect_uris"]
            
            # Add grant_types with default if not specified
            payload["grant_types"] = request_data.get("grant_types", ["authorization_code"])
            
            # Add response_types with default if not specified  
            payload["response_types"] = request_data.get("response_types", ["code"])
            
            # Add application_type with default
            payload["application_type"] = request_data.get("application_type", "web")
            
            # Add token_endpoint_auth_method with default
            payload["token_endpoint_auth_method"] = request_data.get("token_endpoint_auth_method", "client_secret_basic")
            
            # Add optional fields only if they have non-empty values
            optional_fields = ["scope", "contacts", "logo_uri", "client_uri", "policy_uri", "tos_uri", "jwks_uri", "jwks", "software_id", "software_version"]
            for field in optional_fields:
                value = request_data.get(field)
                if value is not None and value != "" and value != []:
                    payload[field] = value
            
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            # Add initial access token if available (request token takes priority over provider token)
            token_to_use = request.initial_access_token or self.initial_access_token
            if token_to_use:
                headers["Authorization"] = f"Bearer {token_to_use}"
                logger.debug(f"Using initial access token: {'from request' if request.initial_access_token else 'from provider config'}")
            else:
                logger.debug("No initial access token provided - proceeding without Authorization header")
            
            # LOG THE EXACT PAYLOAD BEING SENT TO KEYCLOAK
            logger.info(f"🔐 KEYCLOAK: Sending registration request to {self.registration_endpoint}")
            logger.debug(f"🔐 KEYCLOAK: Request payload (clean, no nulls): {json.dumps(payload, indent=2)}")
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.registration_endpoint,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status == 201:
                        # Successful registration
                        client_data = await response.json()
                        logger.info(f"🔐 KEYCLOAK: Raw response from Keycloak: {json.dumps(client_data, indent=2)}")
                        return self._build_registration_response(client_data)
                    elif response.status == 400:
                        try:
                            error_data = await response.json()
                            error_msg = error_data.get("error_description", "Invalid client metadata")
                        except:
                            response_text = await response.text()
                            error_msg = f"Invalid client metadata: {response_text}"
                        raise ClientRegistrationError(f"Registration failed: {error_msg}")
                    elif response.status == 401:
                        raise ClientRegistrationError("Unauthorized: Invalid or missing initial access token")
                    else:
                        response_text = await response.text()
                        raise ClientRegistrationError(f"Registration failed with status {response.status}: {response_text}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"HTTP error during client registration: {e}")
            raise ClientRegistrationError(f"Network error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during client registration: {e}")
            raise ClientRegistrationError(f"Registration failed: {e}")
    
    async def get_client(
        self, 
        client_id: str, 
        registration_access_token: str
    ) -> ClientRegistrationResponse:
        """
        Retrieve client information from Keycloak using the registration access token.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            
        Returns:
            ClientRegistrationResponse: Current client metadata
        """
        try:
            headers = {
                "Authorization": f"Bearer {registration_access_token}",
                "Accept": "application/json"
            }
            
            client_endpoint = f"{self.registration_endpoint}/{client_id}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    client_endpoint,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status == 200:
                        client_data = await response.json()
                        return self._build_registration_response(client_data)
                    elif response.status == 401:
                        raise ClientRegistrationError("Unauthorized: Invalid registration access token")
                    elif response.status == 404:
                        raise ClientRegistrationError(f"Client not found: {client_id}")
                    else:
                        response_text = await response.text()
                        raise ClientRegistrationError(f"Failed to retrieve client: {response_text}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"HTTP error during client retrieval: {e}")
            raise ClientRegistrationError(f"Network error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during client retrieval: {e}")
            raise ClientRegistrationError(f"Client retrieval failed: {e}")
    
    async def update_client(
        self,
        client_id: str,
        registration_access_token: str,
        update_request: ClientUpdateRequest
    ) -> ClientRegistrationResponse:
        """
        Update client configuration in Keycloak.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            update_request: Fields to update
            
        Returns:
            ClientRegistrationResponse: Updated client metadata
        """
        try:
            # Build update payload with only provided fields
            payload = {}
            
            if update_request.client_name is not None:
                payload["client_name"] = update_request.client_name
            if update_request.redirect_uris is not None:
                payload["redirect_uris"] = update_request.redirect_uris
            if update_request.grant_types is not None:
                payload["grant_types"] = update_request.grant_types
            if update_request.response_types is not None:
                payload["response_types"] = update_request.response_types
            if update_request.scope is not None:
                payload["scope"] = update_request.scope
            if update_request.contacts is not None:
                payload["contacts"] = update_request.contacts
            if update_request.logo_uri is not None:
                payload["logo_uri"] = update_request.logo_uri
            if update_request.client_uri is not None:
                payload["client_uri"] = update_request.client_uri
            if update_request.policy_uri is not None:
                payload["policy_uri"] = update_request.policy_uri
            if update_request.tos_uri is not None:
                payload["tos_uri"] = update_request.tos_uri
            
            headers = {
                "Authorization": f"Bearer {registration_access_token}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            client_endpoint = f"{self.registration_endpoint}/{client_id}"
            
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    client_endpoint,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status == 200:
                        client_data = await response.json()
                        return self._build_registration_response(client_data)
                    elif response.status == 400:
                        error_data = await response.json()
                        error_msg = error_data.get("error_description", "Invalid client metadata")
                        raise ClientRegistrationError(f"Update failed: {error_msg}")
                    elif response.status == 401:
                        raise ClientRegistrationError("Unauthorized: Invalid registration access token")
                    elif response.status == 404:
                        raise ClientRegistrationError(f"Client not found: {client_id}")
                    else:
                        response_text = await response.text()
                        raise ClientRegistrationError(f"Update failed: {response_text}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"HTTP error during client update: {e}")
            raise ClientRegistrationError(f"Network error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during client update: {e}")
            raise ClientRegistrationError(f"Client update failed: {e}")
    
    async def delete_client(
        self,
        client_id: str,
        registration_access_token: str
    ) -> bool:
        """
        Delete client registration from Keycloak.
        
        Args:
            client_id: Client identifier
            registration_access_token: Registration access token
            
        Returns:
            bool: True if deletion was successful
        """
        try:
            headers = {
                "Authorization": f"Bearer {registration_access_token}"
            }
            
            client_endpoint = f"{self.registration_endpoint}/{client_id}"
            
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    client_endpoint,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status == 204:
                        return True
                    elif response.status == 401:
                        raise ClientRegistrationError("Unauthorized: Invalid registration access token")
                    elif response.status == 404:
                        raise ClientRegistrationError(f"Client not found: {client_id}")
                    else:
                        response_text = await response.text()
                        raise ClientRegistrationError(f"Deletion failed: {response_text}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"HTTP error during client deletion: {e}")
            raise ClientRegistrationError(f"Network error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during client deletion: {e}")
            raise ClientRegistrationError(f"Client deletion failed: {e}")
    
    async def validate_token(self, token: str) -> bool:
        """
        Validate a token with Keycloak using the introspection endpoint.
        
        Args:
            token: Token to validate
            
        Returns:
            bool: True if token is valid
        """
        try:
            payload = {
                "token": token,
                "token_type_hint": "access_token"
            }
            
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.introspection_endpoint,
                    data=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    
                    if response.status == 200:
                        introspection_data = await response.json()
                        return introspection_data.get("active", False)
                    else:
                        logger.warning(f"Token introspection failed with status {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error during token validation: {e}")
            return False
    
    async def health_check(self) -> bool:
        """
        Check Keycloak server health by calling the OpenID configuration endpoint.
        
        Returns:
            bool: True if Keycloak is accessible
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.well_known_endpoint,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status == 200:
                        config_data = await response.json()
                        # Verify that the registration endpoint is present
                        return "registration_endpoint" in config_data
                    else:
                        return False
                        
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def _build_registration_response(self, client_data: Dict[str, Any]) -> ClientRegistrationResponse:
        """
        Build a ClientRegistrationResponse from Keycloak client data.
        
        Args:
            client_data: Raw client data from Keycloak
            
        Returns:
            ClientRegistrationResponse: Formatted response
        """
        # Handle redirect_uris - now that model supports empty arrays, pass them through
        redirect_uris = client_data.get("redirect_uris", [])
        grant_types = client_data.get("grant_types", [])
        
        logger.info(f"🔐 KEYCLOAK: Processing redirect_uris - grant_types: {grant_types}, redirect_uris: {redirect_uris}")
        logger.info(f"🔐 KEYCLOAK: Passing redirect_uris as-is to response model: {redirect_uris}")
        
        return ClientRegistrationResponse(
            client_id=client_data["client_id"],
            client_secret=client_data.get("client_secret"),
            registration_access_token=client_data.get("registration_access_token"),
            registration_client_uri=client_data.get("registration_client_uri"),
            client_id_issued_at=client_data.get("client_id_issued_at"),
            client_secret_expires_at=client_data.get("client_secret_expires_at"),
            client_name=client_data.get("client_name"),
            redirect_uris=redirect_uris,
            grant_types=grant_types,
            response_types=client_data.get("response_types", []),
            application_type=client_data.get("application_type") or "web",  # Default to "web" if null
            token_endpoint_auth_method=client_data.get("token_endpoint_auth_method"),
            scope=client_data.get("scope"),
            contacts=client_data.get("contacts"),
            logo_uri=client_data.get("logo_uri"),
            client_uri=client_data.get("client_uri"),
            policy_uri=client_data.get("policy_uri"),
            tos_uri=client_data.get("tos_uri"),
            additional_metadata=client_data
        )
