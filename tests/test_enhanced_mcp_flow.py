"""
Comprehensive test suite for the enhanced MCP client registration flow.

Tests both direct registration and discovery flows with proper
MCP specification compliance.
"""

import pytest
import asyncio
import httpx
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from src.mcp_client.services.enhanced_mcp_client import (
    EnhancedMCPClient,
    MCPFlowConfig,
    RegistrationFlow,
    MCPClientCredentials,
    MCPAccessToken,
    RegistrationError,
    TokenError,
    APIError,
    create_mcp_client
)
from src.mcp_client.services.discovery import MCPDiscoveryResult


@pytest.fixture
def mock_discovery_result():
    """Mock discovery result for testing."""
    return MCPDiscoveryResult(
        resource_metadata_url="http://localhost:8001/.well-known/oauth-protected-resource",
        resource_metadata={
            "resource": "http://localhost:8001",
            "authorization_servers": ["http://localhost:8002"]
        },
        authorization_server_url="http://localhost:8002",
        authorization_server_metadata={
            "issuer": "http://localhost:8002",
            "registration_endpoint": "http://localhost:8002/oauth/register",
            "token_endpoint": "http://localhost:8002/oauth/token"
        },
        registration_endpoint="http://localhost:8002/oauth/register",
        token_endpoint="http://localhost:8002/oauth/token",
        authorization_endpoint="http://localhost:8002/oauth/authorize",
        scopes_supported=["read", "write", "flight:read", "flight:book"]
    )


@pytest.fixture
def mock_client_credentials():
    """Mock client credentials for testing."""
    return MCPClientCredentials(
        client_id="test-client-id",
        client_secret="test-client-secret",
        registration_access_token="test-registration-token",
        client_name="Test MCP Client",
        grant_types=["client_credentials"],
        scopes=["read", "write"],
        registration_client_uri="http://localhost:8002/oauth/register/test-client-id"
    )


@pytest.fixture
def mock_access_token():
    """Mock access token for testing."""
    return MCPAccessToken(
        access_token="test-access-token",
        token_type="Bearer",
        expires_in=3600,
        scope="read write"
    )


class TestEnhancedMCPClient:
    """Test the enhanced MCP client."""
    
    @pytest.mark.asyncio
    async def test_discovery_flow_complete(self, mock_discovery_result, mock_client_credentials, mock_access_token):
        """Test complete discovery flow from 401 to API call."""
        config = MCPFlowConfig(
            flow_type=RegistrationFlow.DISCOVERY,
            resource_url="http://localhost:8001/api/v1/flights",
            provider_name="mock",
            client_name="Test Client"
        )
        
        client = EnhancedMCPClient(config)
        
        # Mock HTTP client responses
        with patch.object(client.http_client, 'get') as mock_get, \
             patch.object(client.http_client, 'post') as mock_post, \
             patch.object(client.discovery_service, 'discover_from_header') as mock_discover:
            
            # Step 1: Initial 401 response with WWW-Authenticate header
            mock_401_response = Mock()
            mock_401_response.status_code = 401
            mock_401_response.headers = {
                'WWW-Authenticate': 'Bearer resource_metadata_url="http://localhost:8001/.well-known/oauth-protected-resource"'
            }
            mock_401_response.text = "Unauthorized"
            mock_get.return_value = mock_401_response
            
            # Step 2: Discovery returns proper result
            mock_discover.return_value = mock_discovery_result
            
            # Step 3: Registration succeeds
            mock_reg_response = Mock()
            mock_reg_response.status_code = 201
            mock_reg_response.headers = {"Content-Type": "application/json"}
            mock_reg_response.json.return_value = {
                "client_id": "test-client-id",
                "client_secret": "test-client-secret",
                "registration_access_token": "test-registration-token",
                "client_name": "Test MCP Client",
                "grant_types": ["client_credentials"],
                "scope": "read write"
            }
            mock_reg_response.content = b"response"
            
            # Step 4: Token request succeeds
            mock_token_response = Mock()
            mock_token_response.status_code = 200
            mock_token_response.headers = {"Content-Type": "application/json"}
            mock_token_response.json.return_value = {
                "access_token": "test-access-token",
                "token_type": "Bearer",
                "expires_in": 3600,
                "scope": "read write"
            }
            mock_token_response.content = b"response"
            
            mock_post.side_effect = [mock_reg_response, mock_token_response]
            
            # Test registration
            credentials = await client.register_client()
            assert credentials.client_id == "test-client-id"
            assert credentials.client_secret == "test-client-secret"
            
            # Verify discovery was called
            mock_discover.assert_called_once()
            
            # Test token acquisition
            token = await client.get_access_token()
            assert token.access_token == "test-access-token"
            assert token.token_type == "Bearer"
            
            await client.close()
    
    @pytest.mark.asyncio
    async def test_direct_flow_complete(self, mock_client_credentials, mock_access_token):
        """Test complete direct registration flow."""
        config = MCPFlowConfig(
            flow_type=RegistrationFlow.DIRECT,
            registration_endpoint="http://localhost:8002/oauth/register",
            token_endpoint="http://localhost:8002/oauth/token",
            provider_name="mock",
            client_name="Test Client"
        )
        
        client = EnhancedMCPClient(config)
        
        with patch.object(client.http_client, 'post') as mock_post:
            # Registration response
            mock_reg_response = Mock()
            mock_reg_response.status_code = 201
            mock_reg_response.headers = {"Content-Type": "application/json"}
            mock_reg_response.json.return_value = {
                "client_id": "test-client-id",
                "client_secret": "test-client-secret",
                "registration_access_token": "test-registration-token",
                "client_name": "Test MCP Client",
                "grant_types": ["client_credentials"],
                "scope": "read write"
            }
            mock_reg_response.content = b"response"
            
            # Token response
            mock_token_response = Mock()
            mock_token_response.status_code = 200
            mock_token_response.headers = {"Content-Type": "application/json"}
            mock_token_response.json.return_value = {
                "access_token": "test-access-token",
                "token_type": "Bearer",
                "expires_in": 3600,
                "scope": "read write"
            }
            mock_token_response.content = b"response"
            
            mock_post.side_effect = [mock_reg_response, mock_token_response]
            
            # Test registration
            credentials = await client.register_client()
            assert credentials.client_id == "test-client-id"
            
            # Test token acquisition
            token = await client.get_access_token()
            assert token.access_token == "test-access-token"
            
            await client.close()
    
    @pytest.mark.asyncio
    async def test_api_call_with_token_refresh(self, mock_client_credentials):
        """Test API call with automatic token refresh."""
        config = MCPFlowConfig(
            flow_type=RegistrationFlow.DIRECT,
            registration_endpoint="http://localhost:8002/oauth/register",
            token_endpoint="http://localhost:8002/oauth/token",
            provider_name="mock"
        )
        
        client = EnhancedMCPClient(config)
        client.client_credentials = mock_client_credentials
        
        # Set expired token
        expired_token = MCPAccessToken(
            access_token="expired-token",
            token_type="Bearer",
            expires_in=0  # Expired
        )
        client.access_token = expired_token
        
        with patch.object(client.http_client, 'post') as mock_post, \
             patch.object(client.http_client, 'request') as mock_request:
            
            # Token refresh response
            mock_token_response = Mock()
            mock_token_response.status_code = 200
            mock_token_response.headers = {"Content-Type": "application/json"}
            mock_token_response.json.return_value = {
                "access_token": "new-access-token",
                "token_type": "Bearer",
                "expires_in": 3600,
                "scope": "read write"
            }
            mock_token_response.content = b"response"
            mock_post.return_value = mock_token_response
            
            # API call response
            mock_api_response = Mock()
            mock_api_response.status_code = 200
            mock_api_response.headers = {"Content-Type": "application/json"}
            mock_api_response.json.return_value = {"data": "success"}
            mock_api_response.content = b"response"
            mock_request.return_value = mock_api_response
            
            # Make API call
            response = await client.call_api("GET", "http://localhost:8001/api/v1/flights")
            
            # Verify token was refreshed
            assert client.access_token.access_token == "new-access-token"
            
            # Verify API call was made with new token
            mock_request.assert_called_once()
            call_kwargs = mock_request.call_args[1]
            assert "Authorization" in call_kwargs["headers"]
            assert "new-access-token" in call_kwargs["headers"]["Authorization"]
            
            await client.close()
    
    @pytest.mark.asyncio
    async def test_registration_error_handling(self):
        """Test error handling during registration."""
        config = MCPFlowConfig(
            flow_type=RegistrationFlow.DIRECT,
            registration_endpoint="http://localhost:8002/oauth/register",
            provider_name="mock"
        )
        
        client = EnhancedMCPClient(config)
        
        with patch.object(client.http_client, 'post') as mock_post:
            # Registration fails
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.json.return_value = {
                "error": "invalid_request",
                "error_description": "Missing required fields"
            }
            mock_response.content = b"response"
            mock_post.return_value = mock_response
            
            with pytest.raises(RegistrationError) as exc_info:
                await client.register_client()
            
            assert "Registration failed with status 400" in str(exc_info.value)
            
            await client.close()
    
    @pytest.mark.asyncio
    async def test_discovery_flow_no_www_authenticate(self):
        """Test discovery flow when 401 response lacks WWW-Authenticate header."""
        config = MCPFlowConfig(
            flow_type=RegistrationFlow.DISCOVERY,
            resource_url="http://localhost:8001/api/v1/flights",
            provider_name="mock"
        )
        
        client = EnhancedMCPClient(config)
        
        with patch.object(client.http_client, 'get') as mock_get:
            # 401 response without WWW-Authenticate header
            mock_response = Mock()
            mock_response.status_code = 401
            mock_response.headers = {}  # No WWW-Authenticate header
            mock_response.text = "Unauthorized"
            mock_get.return_value = mock_response
            
            with pytest.raises(RegistrationError) as exc_info:
                await client.register_client()
            
            assert "401 response missing WWW-Authenticate header" in str(exc_info.value)
            
            await client.close()


class TestMCPClientFactory:
    """Test the MCP client factory function."""
    
    def test_create_discovery_client(self):
        """Test creating client for discovery flow."""
        client = create_mcp_client(
            provider="mock",
            resource_url="http://localhost:8001/api/v1/flights",
            client_name="Test Client",
            scopes=["flight:read"]
        )
        
        assert isinstance(client, EnhancedMCPClient)
        assert client.config.flow_type == RegistrationFlow.DISCOVERY
        assert client.config.resource_url == "http://localhost:8001/api/v1/flights"
        assert client.config.provider_name == "mock"
        assert client.config.scopes == ["flight:read"]
    
    def test_create_direct_client(self):
        """Test creating client for direct flow."""
        client = create_mcp_client(
            provider="keycloak",
            registration_endpoint="http://localhost:8080/realms/MyRealm/clients-registrations/openid-connect",
            token_endpoint="http://localhost:8080/realms/MyRealm/protocol/openid-connect/token",
            client_name="Keycloak Client"
        )
        
        assert isinstance(client, EnhancedMCPClient)
        assert client.config.flow_type == RegistrationFlow.DIRECT
        assert client.config.registration_endpoint.endswith("openid-connect")
        assert client.config.provider_name == "keycloak"


class TestMCPAccessToken:
    """Test MCP access token functionality."""
    
    def test_token_expiration_calculation(self):
        """Test token expiration calculation."""
        token = MCPAccessToken(
            access_token="test-token",
            expires_in=3600
        )
        
        assert token.expires_at is not None
        assert not token.is_expired()  # Should not be expired immediately
    
    def test_expired_token_detection(self):
        """Test expired token detection."""
        token = MCPAccessToken(
            access_token="test-token",
            expires_in=0  # Immediately expired
        )
        
        assert token.is_expired()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
