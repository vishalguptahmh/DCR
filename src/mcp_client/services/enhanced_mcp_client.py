"""
Enhanced MCP Client with unified flow handling.

This module implements both MCP flows:
1. Direct client registration (when registration endpoint is known)
2. Resource metadata URL discovery flow (standard MCP flow)

The client automatically detects which flow to use and provides
a unified interface for both scenarios.
"""

from typing import Dict, Any, Optional, List, Union
import asyncio
import httpx
import logging
from datetime import datetime, UTC, timedelta
from dataclasses import dataclass, field
from urllib.parse import urlencode, urljoin
from enum import Enum

from src.shared.logging_utils import mcp_client_logger
from .discovery import MCPDiscoveryService, MCPDiscoveryResult, MCPDiscoveryError


class RegistrationFlow(Enum):
    """Types of client registration flows."""
    DIRECT = "direct"  # Direct registration with known endpoint
    DISCOVERY = "discovery"  # MCP discovery flow with resource metadata URL


@dataclass
class MCPClientCredentials:
    """MCP client credentials from registration."""
    client_id: str
    client_secret: Optional[str] = None
    registration_access_token: Optional[str] = None
    client_name: Optional[str] = None
    grant_types: List[str] = field(default_factory=lambda: ["client_credentials"])
    scopes: List[str] = field(default_factory=list)
    registration_client_uri: Optional[str] = None


@dataclass
class MCPAccessToken:
    """MCP access token information."""
    access_token: str
    token_type: str = "Bearer"
    expires_in: Optional[int] = None
    expires_at: Optional[datetime] = None
    scope: Optional[str] = None
    refresh_token: Optional[str] = None
    
    def __post_init__(self):
        """Calculate expiration time if expires_in is provided."""
        if self.expires_in and not self.expires_at:
            self.expires_at = datetime.now(UTC) + timedelta(seconds=self.expires_in)
    
    def is_expired(self) -> bool:
        """Check if token is expired."""
        if not self.expires_at:
            return False
        return datetime.now(UTC) >= self.expires_at


@dataclass
class MCPFlowConfig:
    """Configuration for MCP flow."""
    flow_type: RegistrationFlow
    resource_url: Optional[str] = None  # URL to trigger discovery
    registration_endpoint: Optional[str] = None  # Direct registration endpoint
    token_endpoint: Optional[str] = None  # Direct token endpoint
    provider_name: str = "unknown"
    client_name: str = "MCP Client"
    redirect_uris: List[str] = field(default_factory=lambda: ["http://localhost:5001/callback"])
    scopes: List[str] = field(default_factory=lambda: [])
    additional: Dict[str, Any]= None


class MCPClientError(Exception):
    """Base exception for MCP client errors."""
    pass


class RegistrationError(MCPClientError):
    """Error during client registration."""
    pass


class TokenError(MCPClientError):
    """Error during token acquisition."""
    pass


class APIError(MCPClientError):
    """Error during API calls."""
    pass


class EnhancedMCPClient:
    """
    Enhanced MCP Client supporting both direct registration and discovery flows.
    
    This client can:
    1. Auto-detect which flow to use based on configuration
    2. Handle MCP discovery flow with resource metadata URL
    3. Perform direct registration when endpoints are known
    4. Manage tokens with automatic refresh
    5. Make authenticated API calls
    6. Provide comprehensive logging
    """
    
    def __init__(self, config: MCPFlowConfig):
        self.config = config
        self.logger = mcp_client_logger
        self.client_credentials: Optional[MCPClientCredentials] = None
        self.access_token: Optional[MCPAccessToken] = None
        self.discovery_result: Optional[MCPDiscoveryResult] = None
        self.discovery_service = MCPDiscoveryService()
        
        # HTTP client with timeout
        self.http_client = httpx.AsyncClient(timeout=30.0)
        
        self.logger.log_flow_step("Client Initialized", {
            "flow_type": config.flow_type.value,
            "provider": config.provider_name,
            "client_name": config.client_name,
            "resource_url": config.resource_url,
            "registration_endpoint": config.registration_endpoint
        })
    
    async def register_client(self) -> MCPClientCredentials:
        """
        Register client using the appropriate flow.
        
        Returns:
            MCPClientCredentials: The registered client credentials
            
        Raises:
            RegistrationError: If registration fails
        """
        try:
            if self.config.flow_type == RegistrationFlow.DISCOVERY:
                return await self._register_via_discovery()
            else:
                return await self._register_direct()
        except Exception as e:
            self.logger.log_error(e, "Client Registration Failed")
            raise RegistrationError(f"Client registration failed: {str(e)}")
    
    async def _register_via_discovery(self) -> MCPClientCredentials:
        """Register client via MCP discovery flow."""
        if not self.config.resource_url:
            raise RegistrationError("Resource URL required for discovery flow")
        
        self.logger.log_flow_step("Starting Discovery Flow", {
            "resource_url": self.config.resource_url
        })
        
        # Step 1: Trigger discovery by accessing protected resource
        try:
            self.logger.log_http_request(
                "GET", self.config.resource_url,
                description="Triggering MCP Discovery"
            )
            
            response = await self.http_client.get(self.config.resource_url)
            
            self.logger.log_http_response(
                response.status_code,
                dict(response.headers),
                response.text if response.status_code != 200 else "Success",
                "Discovery Trigger Response"
            )
            
        except httpx.RequestError as e:
            raise RegistrationError(f"Failed to access resource URL: {str(e)}")
        
        # Step 2: If we get 401, extract WWW-Authenticate header
        if response.status_code == 401:
            www_auth = response.headers.get('WWW-Authenticate', '')
            if not www_auth:
                raise RegistrationError("401 response missing WWW-Authenticate header")
            
            # Step 3: Perform discovery
            try:
                # Use the correct method name and pass headers dict
                response_headers = dict(response.headers)
                response_body = None
                try:
                    response_body = response.json() if response.content else None
                except:
                    pass
                
                self.discovery_result = await self.discovery_service.discover_from_unauthorized_response(
                    response_headers, response_body,self.config.additional["provider_index"]
                )
                self.logger.log_discovery_result(self.discovery_result)
            except MCPDiscoveryError as e:
                raise RegistrationError(f"Discovery failed: {str(e)}")
        
        elif response.status_code == 200:
            # Resource is not protected, check if it provides metadata
            try:
                metadata = response.json()
                if 'authorization_server' in metadata:
                    # Direct metadata response
                    auth_server_url = metadata['authorization_server']
                    
                    # Manually construct discovery result since we have direct metadata
                    resource_metadata = metadata
                    auth_server_metadata = await self.discovery_service.discover_authorization_server(auth_server_url)
                    
                    self.discovery_result = MCPDiscoveryResult(
                        resource_metadata_url=self.config.resource_url,
                        resource_metadata=resource_metadata,
                        authorization_server_url=auth_server_url,
                        authorization_server_metadata=auth_server_metadata,
                        registration_endpoint=auth_server_metadata.get("registration_endpoint"),
                        token_endpoint=auth_server_metadata.get("token_endpoint"),
                        authorization_endpoint=auth_server_metadata.get("authorization_endpoint"),
                        scopes_supported=auth_server_metadata.get("scopes_supported", [])
                    )
                else:
                    raise RegistrationError("Resource does not require authentication and provides no metadata")
            except Exception as e:
                raise RegistrationError(f"Failed to parse resource metadata: {str(e)}")
        else:
            raise RegistrationError(f"Unexpected response status: {response.status_code}")
        
        # Step 4: Register client using discovered endpoints
        if not self.discovery_result:
            raise RegistrationError("Discovery did not complete successfully")
        
        return await self._perform_registration(self.discovery_result.registration_endpoint)
    
    async def _register_direct(self) -> MCPClientCredentials:
        """Register client via direct endpoint."""
        if not self.config.registration_endpoint:
            raise RegistrationError("Registration endpoint required for direct flow")
        
        self.logger.log_flow_step("Starting Direct Registration Flow", {
            "registration_endpoint": self.config.registration_endpoint
        })
        
        return await self._perform_registration(self.config.registration_endpoint)
    
    async def _perform_registration(self, registration_endpoint: str) -> MCPClientCredentials:
        """Perform the actual client registration."""
        registration_request = {
            "client_name": self.config.client_name,
            "redirect_uris": self.config.redirect_uris,
            "grant_types": ["client_credentials"],
            "response_types": ["token"],
            "token_endpoint_auth_method": "client_secret_basic",
            "application_type": "web",
            "scope": " ".join(self.config.scopes)
        }
        
        self.logger.log_http_request(
            "POST", registration_endpoint,
            {"Content-Type": "application/json"},
            registration_request,
            "Client Registration Request"
        )
        
        try:
            response = await self.http_client.post(
                registration_endpoint,
                json=registration_request,
                headers={"Content-Type": "application/json"}
            )
            
            response_data = response.json() if response.content else {}
            
            self.logger.log_http_response(
                response.status_code,   
                dict(response.headers),
                response_data,
                "Client Registration Response"
            )
            
            if response.status_code != 201:
                raise RegistrationError(f"Registration failed with status {response.status_code}: {response_data}")
            
            # Extract credentials
            self.client_credentials = MCPClientCredentials(
                client_id=response_data.get("client_id"),
                client_secret=response_data.get("client_secret"),
                registration_access_token=response_data.get("registration_access_token"),
                client_name=response_data.get("client_name"),
                grant_types=response_data.get("grant_types", ["client_credentials"]),
                scopes=response_data.get("scope", "").split(),
                registration_client_uri=response_data.get("registration_client_uri")
            )
            
            self.logger.log_client_registration(self.client_credentials)
            return self.client_credentials
            
        except httpx.RequestError as e:
            raise RegistrationError(f"HTTP error during registration: {str(e)}")
        except Exception as e:
            raise RegistrationError(f"Unexpected error during registration: {str(e)}")
    
    async def get_access_token(self) -> MCPAccessToken:
        """
        Get access token using client credentials.
        
        Returns:
            MCPAccessToken: The access token
            
        Raises:
            TokenError: If token acquisition fails
        """
        if not self.client_credentials:
            raise TokenError("No client credentials available. Register client first.")
        
        # Determine token endpoint
        token_endpoint = None
        if self.discovery_result:
            token_endpoint = self.discovery_result.token_endpoint
        elif self.config.token_endpoint:
            token_endpoint = self.config.token_endpoint
        else:
            raise TokenError("No token endpoint available")
        
        # Prepare token request
        token_request = {
            "grant_type": "client_credentials",
            "scope": " ".join(self.config.scopes)
        }
        
        # Prepare auth
        auth = (self.client_credentials.client_id, self.client_credentials.client_secret)
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        
        self.logger.log_http_request(
            "POST", token_endpoint,
            headers,
            token_request,
            "Token Request"
        )
        
        try:
            response = await self.http_client.post(
                token_endpoint,
                data=token_request,
                auth=auth,
                headers=headers
            )
            
            response_data = response.json() if response.content else {}
            
            self.logger.log_http_response(
                response.status_code,
                dict(response.headers),
                response_data,
                "Token Response"
            )
            
            if response.status_code != 200:
                raise TokenError(f"Token request failed with status {response.status_code}: {response_data}")
            
            # Extract token
            self.access_token = MCPAccessToken(
                access_token=response_data.get("access_token"),
                token_type=response_data.get("token_type", "Bearer"),
                expires_in=response_data.get("expires_in"),
                scope=response_data.get("scope"),
                refresh_token=response_data.get("refresh_token")
            )
            
            self.logger.log_flow_step("Token Acquired", {
                "token_type": self.access_token.token_type,
                "expires_in": self.access_token.expires_in,
                "scope": self.access_token.scope
            })
            
            return self.access_token
            
        except httpx.RequestError as e:
            raise TokenError(f"HTTP error during token request: {str(e)}")
        except Exception as e:
            raise TokenError(f"Unexpected error during token request: {str(e)}")
    
    async def call_api(self, method: str, url: str, **kwargs) -> httpx.Response:
        """
        Make an authenticated API call.
        
        Args:
            method: HTTP method
            url: API endpoint URL
            **kwargs: Additional arguments for httpx request
            
        Returns:
            httpx.Response: The API response
            
        Raises:
            APIError: If API call fails
        """
        # Ensure we have a valid token
        if not self.access_token or self.access_token.is_expired():
            self.logger.log_flow_step("Token Refresh Required")
            await self.get_access_token()
        
        # Add authorization header
        headers = kwargs.get("headers", {})
        headers["Authorization"] = f"{self.access_token.token_type} {self.access_token.access_token}"
        kwargs["headers"] = headers
        
        self.logger.log_http_request(
            method, url,
            headers,
            kwargs.get("json") or kwargs.get("data"),
            f"Authenticated API Call ({method})"
        )
        
        try:
            response = await self.http_client.request(method, url, **kwargs)
            
            response_data = None
            try:
                response_data = response.json() if response.content else {}
            except:
                response_data = response.text
            
            self.logger.log_http_response(
                response.status_code,
                dict(response.headers),
                response_data,
                f"API Response ({method})"
            )
            
            return response
            
        except httpx.RequestError as e:
            self.logger.log_error(e, f"API call failed ({method} {url})")
            raise APIError(f"API call failed: {str(e)}")
    
    async def close(self):
        """Close the HTTP client."""
        await self.http_client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Factory function for easy client creation
def create_mcp_client(
    provider: str = "mock",
    resource_url: Optional[str] = None,
    registration_endpoint: Optional[str] = None,
    token_endpoint: Optional[str] = None,
    client_name: str = "MCP Client",
    scopes: List[str] = None,
    additional: Dict[str, Any]= None
) -> EnhancedMCPClient:
    """
    Factory function to create MCP client with appropriate configuration.
    
    Args:
        provider: Provider name (mock, keycloak, okta)
        resource_url: URL to trigger discovery (for discovery flow)
        registration_endpoint: Direct registration endpoint (for direct flow)
        token_endpoint: Direct token endpoint (for direct flow)
        client_name: Client application name
        scopes: Requested scopes
        
    Returns:
        EnhancedMCPClient: Configured client instance
    """
    if scopes is None:
        scopes = ["read", "write"]
    
    # Determine flow type
    flow_type = RegistrationFlow.DISCOVERY if resource_url else RegistrationFlow.DIRECT
    
    config = MCPFlowConfig(
        flow_type=flow_type,
        resource_url=resource_url,
        registration_endpoint=registration_endpoint,
        token_endpoint=token_endpoint,
        provider_name=provider,
        client_name=client_name,
        scopes=scopes,
        additional=additional
    )
    
    return EnhancedMCPClient(config)
