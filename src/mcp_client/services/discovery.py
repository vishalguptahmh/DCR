"""
MCP Discovery Service

This service implements the client-side MCP discovery flow:
1. Parse WWW-Authenticate header from unauthorized responses
2. Fetch resource metadata from the provided URL
3. Discover authorization server metadata
4. Return discovery information for client registration
"""

import re
import httpx
import logging
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urljoin, urlparse
from dataclasses import dataclass
logger = logging.getLogger(__name__)


@dataclass
class MCPDiscoveryResult:
    """Result of MCP discovery process."""
    resource_metadata_url: str
    resource_metadata: Dict[str, Any]
    authorization_server_url: str
    authorization_server_metadata: Dict[str, Any]
    registration_endpoint: str
    token_endpoint: str
    authorization_endpoint: str
    scopes_supported: list[str]


class MCPDiscoveryError(Exception):
    """Base exception for MCP discovery errors."""
    pass


class ResourceMetadataError(MCPDiscoveryError):
    """Error fetching or parsing resource metadata."""
    pass


class AuthorizationServerDiscoveryError(MCPDiscoveryError):
    """Error discovering authorization server metadata."""
    pass


class MCPDiscoveryService:
    """
    Service for performing MCP discovery flow.
    
    Implements the complete discovery chain:
    unauthorized response → resource metadata → authorization server metadata
    """
    
    def __init__(self, timeout: int = 30):
        """
        Initialize discovery service.
        
        Args:
            timeout: HTTP request timeout in seconds
        """
        self.timeout = timeout
        self.logger = logger.getChild(self.__class__.__name__)
    
    async def discover_from_unauthorized_response(
        self, 
        response_headers: Dict[str, str],
        response_body: Optional[Dict[str, Any]] = None,
        providerIndex: Optional[int] = None,
    ) -> MCPDiscoveryResult:
        """
        Perform complete MCP discovery from an unauthorized response.
        
        Args:
            response_headers: Headers from 401 response
            response_body: Optional response body with additional metadata
            
        Returns:
            MCPDiscoveryResult: Complete discovery information
            
        Raises:
            MCPDiscoveryError: If any step of discovery fails
        """
        self.logger.info("Starting MCP discovery from unauthorized response")
        
        try:
            # Step 1: Extract resource metadata URL from WWW-Authenticate header
            resource_metadata_url = self._parse_www_authenticate_header(response_headers)
            self.logger.info(f"Extracted resource metadata URL: {resource_metadata_url}")
            
            # Step 2: Fetch resource metadata
            resource_metadata = await self.fetch_resource_metadata(resource_metadata_url)
            self.logger.info(f"Fetched resource metadata: {resource_metadata}")
            
            # Step 3: Discover authorization server metadata
            auth_server_urls = resource_metadata.get("authorization_servers")
            if not auth_server_urls:
                raise ResourceMetadataError("No authorization_server in resource metadata")
            
          
            auth_server_url = auth_server_urls[providerIndex]
            
            auth_server_metadata = await self.discover_authorization_server(auth_server_url)
            self.logger.info(f"Discovered authorization server metadata: {auth_server_metadata}")
            
            # Step 4: Extract key endpoints
            registration_endpoint = auth_server_metadata.get("registration_endpoint")
            token_endpoint = auth_server_metadata.get("token_endpoint")
            authorization_endpoint = auth_server_metadata.get("authorization_endpoint")
            
            if not all([registration_endpoint, token_endpoint]):
                raise AuthorizationServerDiscoveryError(
                    "Missing required endpoints in authorization server metadata"
                )
            
            # Step 5: Combine scope information
            scopes_supported = resource_metadata.get("scopes_supported", [])
            auth_scopes = auth_server_metadata.get("scopes_supported", [])
            combined_scopes = list(set(scopes_supported + auth_scopes))
            
            result = MCPDiscoveryResult(
                resource_metadata_url=resource_metadata_url,
                resource_metadata=resource_metadata,
                authorization_server_url=auth_server_url,
                authorization_server_metadata=auth_server_metadata,
                registration_endpoint=registration_endpoint,
                token_endpoint=token_endpoint,
                authorization_endpoint=authorization_endpoint,
                scopes_supported=combined_scopes
            )
            
            self.logger.info("MCP discovery completed successfully")
            return result
            
        except Exception as e:
            self.logger.error(f"MCP discovery failed: {e}")
            raise MCPDiscoveryError(f"Discovery failed: {e}") from e
    
    def _parse_www_authenticate_header(self, headers: Dict[str, str]) -> str:
        """
        Parse WWW-Authenticate header to extract resource metadata URL.
        
        Args:
            headers: Response headers
            
        Returns:
            str: Resource metadata URL
            
        Raises:
            MCPDiscoveryError: If header is missing or malformed
        """
        www_auth = headers.get("WWW-Authenticate") or headers.get("www-authenticate")
        if not www_auth:
            raise MCPDiscoveryError("Missing WWW-Authenticate header")
        
        self.logger.debug(f"Parsing WWW-Authenticate header: {www_auth}")
        
        # Parse resource_metadata_url parameter
        metadata_url_match = re.search(r'resource_metadata_url="([^"]+)"', www_auth)
        if not metadata_url_match:
            raise MCPDiscoveryError("No resource_metadata_url in WWW-Authenticate header")
        
        return metadata_url_match.group(1)
    
    async def fetch_resource_metadata(self, metadata_url: str) -> Dict[str, Any]:
        """
        Fetch MCP resource metadata from the provided URL.
        
        Args:
            metadata_url: URL to fetch metadata from
            
        Returns:
            dict: Resource metadata
            
        Raises:
            ResourceMetadataError: If fetching or parsing fails
        """
        self.logger.info(f"Fetching resource metadata from: {metadata_url}")
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(metadata_url)
                response.raise_for_status()
                
                metadata = response.json()
                
                # Validate required fields
                required_fields = ["resource", "authorization_servers", "scopes_supported"]
                missing_fields = [field for field in required_fields if field not in metadata]
                if missing_fields:
                    raise ResourceMetadataError(f"Missing required fields: {missing_fields}")
                
                self.logger.debug(f"Resource metadata validated: {metadata}")
                return metadata
                
        except httpx.HTTPStatusError as e:
            raise ResourceMetadataError(f"HTTP error fetching metadata: {e.response.status_code}")
        except httpx.RequestError as e:
            raise ResourceMetadataError(f"Request error fetching metadata: {e}")
        except ValueError as e:
            raise ResourceMetadataError(f"Invalid JSON in metadata response: {e}")
    
    async def discover_authorization_server(self, auth_server_url: str) -> Dict[str, Any]:
        """
        Discover authorization server metadata by appending /.well-known/oauth-authorization-server.
        
        Args:
            auth_server_url: Base URL of authorization server
            
        Returns:
            dict: Authorization server metadata
            
        Raises:
            AuthorizationServerDiscoveryError: If discovery fails
        """
        # Construct well-known OAuth metadata URL
        metadata_url = auth_server_url + "/.well-known/oauth-authorization-server"
        self.logger.info(f"Discovering authorization server metadata: {metadata_url}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(metadata_url)
                response.raise_for_status()
                
                metadata = response.json()
                
                # Validate required OAuth metadata fields
                required_fields = [
                    "issuer", "token_endpoint", "authorization_endpoint"
                ]
                missing_fields = [field for field in required_fields if field not in metadata]
                if missing_fields:
                    self.logger.warning(f"Missing recommended fields in OAuth metadata: {missing_fields}")
                
                # Check for registration endpoint (required for DCR)
                if "registration_endpoint" not in metadata:
                    raise AuthorizationServerDiscoveryError(
                        "No registration_endpoint in authorization server metadata (DCR not supported)"
                    )
                
                self.logger.debug(f"Authorization server metadata validated: {metadata}")
                return metadata
                
        except httpx.HTTPStatusError as e:
            raise AuthorizationServerDiscoveryError(
                f"HTTP error discovering auth server: {e.response.status_code}"
            )
        except httpx.RequestError as e:
            raise AuthorizationServerDiscoveryError(f"Request error discovering auth server: {e}")
        except ValueError as e:
            raise AuthorizationServerDiscoveryError(f"Invalid JSON in auth server response: {e}")
    
    async def perform_dynamic_registration(
        self, 
        registration_endpoint: str,
        client_metadata: Dict[str, Any],
        initial_access_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Perform dynamic client registration at the discovered endpoint.
        
        Args:
            registration_endpoint: DCR endpoint URL
            client_metadata: Client metadata for registration
            initial_access_token: Optional initial access token
            
        Returns:
            dict: Client registration response
            
        Raises:
            MCPDiscoveryError: If registration fails
        """
        self.logger.info(f"Performing dynamic client registration at: {registration_endpoint}")
        
        try:
            headers = {"Content-Type": "application/json"}
            if initial_access_token:
                headers["Authorization"] = f"Bearer {initial_access_token}"
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    registration_endpoint,
                    json=client_metadata,
                    headers=headers
                )
                response.raise_for_status()
                
                registration_response = response.json()
                
                # Validate registration response
                required_fields = ["client_id"]
                missing_fields = [field for field in required_fields if field not in registration_response]
                if missing_fields:
                    raise MCPDiscoveryError(f"Invalid registration response, missing: {missing_fields}")
                
                self.logger.info(f"Dynamic registration successful for client: {registration_response.get('client_id')}")
                return registration_response
                
        except httpx.HTTPStatusError as e:
            error_detail = "Unknown error"
            try:
                error_detail = e.response.json().get("error_description", str(e))
            except:
                pass
            raise MCPDiscoveryError(f"Registration failed ({e.response.status_code}): {error_detail}")
        except httpx.RequestError as e:
            raise MCPDiscoveryError(f"Request error during registration: {e}")
        except ValueError as e:
            raise MCPDiscoveryError(f"Invalid JSON in registration response: {e}")
    
    def extract_metadata_from_response_body(self, response_body: Dict[str, Any]) -> Optional[str]:
        """
        Extract metadata URL from response body as fallback.
        
        Args:
            response_body: Response body from 401 error
            
        Returns:
            Optional metadata URL
        """
        if not response_body:
            return None
        
        # Check common locations for metadata URL in error responses
        detail = response_body.get("detail", {})
        if isinstance(detail, dict):
            return detail.get("metadata_url")
        
        return response_body.get("metadata_url")
    
    async def validate_discovery_result(self, result: MCPDiscoveryResult) -> bool:
        """
        Validate that discovery result contains all necessary information.
        
        Args:
            result: Discovery result to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            # Check that all required URLs are present and valid
            required_urls = [
                result.registration_endpoint,
                result.token_endpoint,
                result.authorization_endpoint
            ]
            
            for url in required_urls:
                if not url or not url.startswith("http"):
                    return False
            
            # Check that scopes are available
            if not result.scopes_supported:
                return False
            
            return True
            
        except Exception:
            return False
