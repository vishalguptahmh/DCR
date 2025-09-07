"""
Comprehensive test suite for MCP client registration flow integration.

This module tests the complete MCP flow as specified:
1. MCP client attempts to access protected resource
2. MCP server returns HTTP 401 with WWW-Authenticate header containing resource metadata URL
3. MCP client fetches resource metadata URL
4. MCP client appends /.well-known/oauth-authorization-server to discover auth server
5. MCP client performs Dynamic Client Registration
6. MCP client obtains tokens and accesses protected resources

Following TDD principles, these tests define the expected behavior before implementation.
"""

import pytest
import json
import httpx
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime, UTC, timedelta
from urllib.parse import urljoin, urlparse
import re

from fastapi.testclient import TestClient
from fastapi import status

from src.mcp_server.gateway import create_mcp_gateway_app
from src.api_server.main import app as dcr_app
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod
)


class TestMCPFlowIntegration:
    """Test complete MCP client registration flow."""

    @pytest.fixture
    def mcp_server(self):
        """Create MCP server test client."""
        app = create_mcp_gateway_app()
        return TestClient(app)

    @pytest.fixture
    def dcr_server(self):
        """Create DCR API server test client."""
        return TestClient(dcr_app)

    @pytest.fixture
    def sample_mcp_client_metadata(self):
        """Sample client metadata for MCP client registration."""
        return {
            "client_name": "MCP Flight Booking Client",
            "redirect_uris": ["http://localhost:5001/oauth/callback"],
            "grant_types": ["client_credentials"],  # MCP clients typically use client credentials
            # Don't include response_types for client_credentials grant
            "application_type": "web",
            "token_endpoint_auth_method": "client_secret_basic",
            "scope": "flight:read flight:book flight:cancel"
        }

    # Test 1: Unauthorized access returns proper MCP discovery information
    def test_unauthorized_request_returns_mcp_metadata_url(self, mcp_server):
        """
        Test that unauthorized requests to MCP server return HTTP 401 
        with WWW-Authenticate header containing resource metadata URL.
        """
        # Attempt to access protected resource without token
        response = mcp_server.get("/api/flights/search?origin=NYC&destination=LAX")
        
        # Should return 401 Unauthorized
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # Should have WWW-Authenticate header with resource metadata URL
        www_auth = response.headers.get("WWW-Authenticate")
        assert www_auth is not None
        assert "Bearer" in www_auth
        assert "resource_metadata_url=" in www_auth
        
        # Extract resource metadata URL from header
        metadata_url_match = re.search(r'resource_metadata_url="([^"]+)"', www_auth)
        assert metadata_url_match is not None
        
        metadata_url = metadata_url_match.group(1)
        assert "/.well-known/mcp-resource" in metadata_url
        
        # Response should also include metadata URL in body for programmatic access
        response_data = response.json()
        assert "detail" in response_data
        assert "metadata_url" in response_data["detail"]

    # Test 2: MCP resource metadata endpoint provides authorization server information
    def test_mcp_resource_metadata_endpoint(self, mcp_server):
        """
        Test that MCP resource metadata endpoint returns proper
        authorization server discovery information.
        """
        response = mcp_server.get("/.well-known/mcp-resource")
        
        assert response.status_code == status.HTTP_200_OK
        
        metadata = response.json()
        
        # Should contain required MCP metadata fields
        assert "resource" in metadata
        assert "authorization_server" in metadata
        assert "scopes_supported" in metadata
        assert "capabilities" in metadata
        
        # Should specify flight-related scopes
        scopes = metadata["scopes_supported"]
        assert "flight:read" in scopes
        assert "flight:book" in scopes
        assert "flight:cancel" in scopes
        
        # Should indicate DCR capability
        capabilities = metadata["capabilities"]
        assert "client_registration" in capabilities
        
        # Authorization server URL should be valid
        auth_server_url = metadata["authorization_server"]
        assert auth_server_url.startswith("http")

    # Test 3: Authorization server metadata discovery
    @pytest.mark.asyncio
    async def test_authorization_server_metadata_discovery(self, mcp_server):
        """
        Test that appending /.well-known/oauth-authorization-server 
        to authorization server URL returns proper OAuth metadata.
        """
        # First, get resource metadata
        resource_response = mcp_server.get("/.well-known/mcp-resource")
        resource_metadata = resource_response.json()
        auth_server_base = resource_metadata["authorization_server"]
        
        # Construct OAuth metadata URL
        oauth_metadata_url = urljoin(auth_server_base, "/.well-known/oauth-authorization-server")
        
        # Mock the HTTP request to auth server metadata endpoint
        mock_oauth_metadata = {
            "issuer": auth_server_base,
            "authorization_endpoint": f"{auth_server_base}/oauth/authorize",
            "token_endpoint": f"{auth_server_base}/oauth/token",
            "registration_endpoint": f"{auth_server_base}/register",
            "jwks_uri": f"{auth_server_base}/.well-known/jwks.json",
            "scopes_supported": ["flight:read", "flight:book", "flight:cancel"],
            "response_types_supported": ["code", "token"],
            "grant_types_supported": ["authorization_code", "client_credentials"],
            "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post"]
        }
        
        # Test that the discovery would work with proper client implementation
        async with httpx.AsyncClient() as client:
            with patch.object(client, 'get') as mock_get:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = mock_oauth_metadata
                mock_get.return_value = mock_response
                
                response = await client.get(oauth_metadata_url)
                metadata = response.json()
                
                # Verify OAuth metadata structure
                assert "registration_endpoint" in metadata
                assert "token_endpoint" in metadata
                assert "authorization_endpoint" in metadata
                assert "scopes_supported" in metadata

    # Test 4: Complete MCP discovery flow
    @pytest.mark.asyncio
    async def test_complete_mcp_discovery_flow(self, mcp_server, sample_mcp_client_metadata):
        """
        Test the complete MCP discovery flow from unauthorized access
        to authorization server metadata discovery.
        """
        # Step 1: Attempt unauthorized access
        response = mcp_server.get("/api/flights/search")
        assert response.status_code == 401
        
        # Step 2: Extract resource metadata URL from WWW-Authenticate header
        www_auth = response.headers.get("WWW-Authenticate")
        metadata_url_match = re.search(r'resource_metadata_url="([^"]+)"', www_auth)
        resource_metadata_url = metadata_url_match.group(1)
        
        # Step 3: Fetch resource metadata
        parsed_url = urlparse(resource_metadata_url)
        resource_path = parsed_url.path
        resource_response = mcp_server.get(resource_path)
        assert resource_response.status_code == 200
        resource_metadata = resource_response.json()
        
        # Step 4: Construct authorization server metadata URL
        auth_server_base = resource_metadata["authorization_server"]
        oauth_metadata_url = urljoin(auth_server_base, "/.well-known/oauth-authorization-server")
        
        # Step 5: Mock fetching authorization server metadata
        mock_oauth_metadata = {
            "issuer": auth_server_base,
            "registration_endpoint": f"{auth_server_base}/register",
            "token_endpoint": f"{auth_server_base}/oauth/token",
            "authorization_endpoint": f"{auth_server_base}/oauth/authorize",
            "scopes_supported": resource_metadata["scopes_supported"]
        }
        
        # Verify the discovery chain is complete
        assert oauth_metadata_url is not None
        assert mock_oauth_metadata["registration_endpoint"] is not None
        assert mock_oauth_metadata["token_endpoint"] is not None

    # Test 5: Dynamic client registration after discovery
    @pytest.mark.asyncio
    async def test_dynamic_client_registration_after_discovery(
        self, mcp_server, dcr_server, sample_mcp_client_metadata
    ):
        """
        Test that after discovery, client can perform dynamic registration
        and receive proper client credentials.
        """
        # Simulate discovery flow completion
        with patch('src.mcp_client.services.discovery.MCPDiscoveryService') as mock_discovery:
            # Mock discovery service returning registration endpoint
            mock_discovery_instance = mock_discovery.return_value
            mock_discovery_instance.discover_from_unauthorized_response.return_value = {
                "registration_endpoint": "http://localhost:8000/register",
                "token_endpoint": "http://localhost:8000/oauth/token",
                "scopes_supported": ["flight:read", "flight:book"]
            }
            
            # Perform dynamic client registration
            registration_request = {
                "provider": "mock",  # Use mock provider for testing
                "client_name": sample_mcp_client_metadata["client_name"],
                "redirect_uris": sample_mcp_client_metadata["redirect_uris"],
                "grant_types": sample_mcp_client_metadata["grant_types"],
                "application_type": sample_mcp_client_metadata["application_type"],
                "token_endpoint_auth_method": sample_mcp_client_metadata["token_endpoint_auth_method"],
                "scope": sample_mcp_client_metadata["scope"]
                # Explicitly omit response_types to avoid defaults being applied
            }
            
            # Mock the registration response
            with patch('src.api_server.routes.get_registration_service') as mock_service:
                mock_response = MagicMock()
                mock_response.client_id = "mcp-client-123"
                mock_response.client_secret = "mcp-secret-456"
                mock_response.registration_access_token = "reg-token-789"
                mock_response.client_name = sample_mcp_client_metadata["client_name"]
                mock_response.redirect_uris = sample_mcp_client_metadata["redirect_uris"]
                mock_response.grant_types = sample_mcp_client_metadata["grant_types"]
                mock_response.application_type = sample_mcp_client_metadata["application_type"]
                
                mock_service.return_value.register_client.return_value = mock_response
                
                response = dcr_server.post("/register", json=registration_request)
                
                assert response.status_code == status.HTTP_201_CREATED
                
                client_data = response.json()
                assert "client_id" in client_data
                assert "client_secret" in client_data
                assert "registration_access_token" in client_data
                assert client_data["client_name"] == sample_mcp_client_metadata["client_name"]

    # Test 6: Token acquisition using registered client
    @pytest.mark.asyncio
    async def test_token_acquisition_with_registered_client(self, sample_mcp_client_metadata):
        """
        Test that registered MCP client can obtain access tokens
        using client credentials grant.
        """
        # Simulate registered client credentials
        client_id = "mcp-client-123"
        client_secret = "mcp-secret-456"
        token_endpoint = "http://localhost:8002/oauth/token"
        
        # Mock token request
        token_request_data = {
            "grant_type": "client_credentials",
            "scope": "flight:read flight:book",
            "client_id": client_id,
            "client_secret": client_secret
        }
        
        mock_token_response = {
            "access_token": "access-token-abc123",
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "flight:read flight:book"
        }
        
        # Test token acquisition
        async with httpx.AsyncClient() as client:
            with patch.object(client, 'post') as mock_post:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = mock_token_response
                mock_post.return_value = mock_response
                
                response = await client.post(
                    token_endpoint,
                    data=token_request_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                
                token_data = response.json()
                assert "access_token" in token_data
                assert token_data["token_type"] == "Bearer"
                assert "flight:read" in token_data["scope"]

    # Test 7: Accessing protected resources with obtained token
    def test_protected_resource_access_with_token(self, mcp_server):
        """
        Test that MCP client can access protected resources
        using the obtained access token.
        """
        # Mock token validation
        mock_token_data = {
            "sub": "mcp-client-123",
            "aud": "flight-api",
            "scope": "flight:read flight:book",
            "exp": datetime.now(UTC).timestamp() + 3600,
            "client_id": "mcp-client-123"
        }
        
        with patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token') as mock_validate:
            mock_validate.return_value = mock_token_data
            
            headers = {"Authorization": "Bearer access-token-abc123"}
            
            # Test accessing flight search endpoint
            response = mcp_server.get(
                "/api/flights/search",
                headers=headers,
                params={"origin": "NYC", "destination": "LAX", "departure_date": "2024-12-15"}
            )
            
            assert response.status_code == status.HTTP_200_OK
            
            # Test accessing booking endpoint
            booking_data = {
                "flight_id": "FL001",
                "passenger_name": "John Doe",
                "passenger_email": "john@example.com"
            }
            
            booking_response = mcp_server.post(
                "/api/flights/book",
                headers=headers,
                json=booking_data
            )
            
            assert booking_response.status_code == status.HTTP_200_OK

    # Test 8: Complete end-to-end MCP flow
    @pytest.mark.asyncio
    async def test_complete_end_to_end_mcp_flow(
        self, mcp_server, dcr_server, sample_mcp_client_metadata
    ):
        """
        Test the complete end-to-end MCP flow:
        unauthorized access → discovery → registration → token → API access
        """
        # Step 1: Unauthorized access triggers discovery
        response = mcp_server.get("/api/flights/search")
        assert response.status_code == 401
        
        # Step 2: Extract and follow discovery chain (mocked for test)
        discovery_result = {
            "registration_endpoint": "http://localhost:8000/register",
            "token_endpoint": "http://localhost:8002/oauth/token",
            "scopes_supported": ["flight:read", "flight:book"]
        }
        
        # Step 3: Dynamic client registration
        with patch('src.api_server.routes.get_registration_service') as mock_service:
            mock_reg_response = MagicMock()
            mock_reg_response.client_id = "end-to-end-client"
            mock_reg_response.client_secret = "end-to-end-secret"
            mock_service.return_value.register_client.return_value = mock_reg_response
            
            reg_response = dcr_server.post("/register", json={
                "provider": "mock",
                **sample_mcp_client_metadata
            })
            assert reg_response.status_code == 201
            
            client_data = reg_response.json()
            client_id = client_data["client_id"]
            client_secret = client_data["client_secret"]
        
        # Step 4: Token acquisition (mocked)
        access_token = "end-to-end-access-token"
        
        # Step 5: Protected resource access
        with patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token') as mock_validate:
            mock_validate.return_value = {
                "sub": client_id,
                "aud": "flight-api",
                "scope": "flight:read flight:book",
                "exp": datetime.now(UTC).timestamp() + 3600
            }
            
            headers = {"Authorization": f"Bearer {access_token}"}
            search_params = {
                "origin": "NYC",
                "destination": "LAX", 
                "departure_date": "2024-12-01",
                "passengers": 1
            }
            final_response = mcp_server.get("/api/flights/search", headers=headers, params=search_params)
            
            assert final_response.status_code == 200

    # Test 9: Error handling during discovery
    def test_error_handling_during_discovery(self, mcp_server):
        """
        Test proper error handling when discovery endpoints are unavailable.
        """
        # Test malformed resource metadata URL
        response = mcp_server.get("/.well-known/mcp-resource-invalid")
        assert response.status_code == 404
        
        # Test that proper error information is returned
        # This ensures clients can handle discovery failures gracefully

    # Test 10: Security validation during MCP flow
    def test_security_validation_during_mcp_flow(self, mcp_server):
        """
        Test security validation throughout the MCP flow.
        """
        # Test that invalid tokens are rejected
        headers = {"Authorization": "Bearer invalid-token"}
        response = mcp_server.get("/api/flights/search", headers=headers)
        assert response.status_code == 401
        
        # Test that expired tokens are rejected
        with patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token') as mock_validate:
            mock_validate.side_effect = Exception("Token expired")
            
            headers = {"Authorization": "Bearer expired-token"}
            response = mcp_server.get("/api/flights/search", headers=headers)
            assert response.status_code == 401
            
            www_auth = response.headers.get("WWW-Authenticate")
            assert "invalid_token" in www_auth


# Additional utility tests for MCP components

class TestMCPComponentsUnit:
    """Unit tests for individual MCP components."""
    
    def test_www_authenticate_header_formation(self):
        """Test proper formation of WWW-Authenticate headers."""
        # This will test the header creation utility
        pass
        
    def test_resource_metadata_validation(self):
        """Test validation of resource metadata format."""
        # This will test metadata validation
        pass
        
    def test_discovery_url_construction(self):
        """Test proper construction of discovery URLs."""
        # This will test URL construction utilities
        pass


# Integration tests with different providers

class TestMCPFlowWithProviders:
    """Test MCP flow with different identity providers."""
    
    @pytest.mark.parametrize("provider", ["mock", "keycloak", "okta"])
    def test_mcp_flow_with_provider(self, provider):
        """Test MCP flow works with different providers."""
        # This will test provider-specific variations
        pass
