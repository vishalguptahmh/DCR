"""
Comprehensive unit tests for FastAPI endpoints.

These tests cover the REST API implementation for Dynamic Client Registration
following RFC 7591 HTTP API specifications.
"""

import pytest
import json
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch
from datetime import datetime, UTC, timedelta

from fastapi import status
from src.api_server.main import app
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod,
)
from src.auth_server.base import (
    ClientRegistrationError,
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)
from src.shared.registration import ClientRegistrationService


def create_test_client():
    """Create AsyncClient for testing with proper ASGI transport."""
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


class TestClientRegistrationEndpoints:
    """Test client registration API endpoints."""
    
    @pytest.fixture
    async def client(self):
        """Create test client."""
        async with create_test_client() as ac:
            yield ac
    
    @pytest.fixture
    def mock_registration_service(self):
        """Mock the registration service."""
        from src.shared.dependencies import get_registration_service
        from unittest.mock import Mock
        
        mock_service = Mock(spec=ClientRegistrationService)
        app.dependency_overrides[get_registration_service] = lambda: mock_service
        yield mock_service
        # Clean up after test
        app.dependency_overrides.clear()
    
    @pytest.mark.asyncio
    async def test_register_client_success(self, client, mock_registration_service):
        """Test successful client registration."""
        # Setup mock response
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.register_client.return_value = mock_response
        
        # Make request
        request_data = {
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "application_type": "web",
            "token_endpoint_auth_method": "client_secret_basic",
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        # Verify response
        assert response.status_code == status.HTTP_201_CREATED
        assert response.headers["content-type"] == "application/json"
        
        response_data = response.json()
        assert response_data["client_id"] == "test-client-id"
        assert response_data["client_secret"] == "test-client-secret"
        assert response_data["registration_access_token"] == "test-access-token"
        assert response_data["registration_client_uri"] == "http://test/clients/test-client-id"
        
        # Verify service was called correctly
        mock_registration_service.register_client.assert_called_once()
        call_args = mock_registration_service.register_client.call_args[0][0]
        assert isinstance(call_args, ClientRegistrationRequest)
        assert [str(uri) for uri in call_args.redirect_uris] == ["https://example.com/callback"]
    
    @pytest.mark.asyncio
    async def test_register_client_with_initial_access_token(self, client, mock_registration_service):
        """Test client registration with initial access token."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id-2",
            client_secret="test-client-secret-2",
            registration_access_token="test-access-token-2",
            registration_client_uri="http://test/clients/test-client-id-2",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.register_client.return_value = mock_response
        
        request_data = {
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "application_type": "web",
            "token_endpoint_auth_method": "client_secret_basic",
            "initial_access_token": "initial-token-123"
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer initial-token-123"
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        response_data = response.json()
        assert response_data["client_id"] == "test-client-id-2"
        
        # Verify initial access token was passed
        call_args = mock_registration_service.register_client.call_args[0][0]
        assert call_args.initial_access_token == "initial-token-123"
    
    @pytest.mark.asyncio
    async def test_register_client_invalid_request(self, client, mock_registration_service):
        """Test client registration with invalid request data."""
        mock_registration_service.register_client.side_effect = InvalidRequestError("Invalid redirect URI")
        
        request_data = {
            "redirect_uris": ["https://valid-uri.com"],  # Valid URI format but service rejects it
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "Invalid redirect URI" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_register_client_server_error(self, client, mock_registration_service):
        """Test client registration with server error."""
        mock_registration_service.register_client.side_effect = ClientRegistrationError("Server error")
        
        request_data = {
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        response_data = response.json()
        assert response_data["error"] == "server_error"
        assert "Server error" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_get_client_success(self, client, mock_registration_service):
        """Test successful client retrieval."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.get_client.return_value = mock_response
        
        response = await client.get(
            "/clients/test-client-id",
            headers={"Authorization": "Bearer test-access-token"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        response_data = response.json()
        assert response_data["client_id"] == "test-client-id"
        assert response_data["client_secret"] == "test-client-secret"
        
        mock_registration_service.get_client.assert_called_once_with(
            "test-client-id", "test-access-token"
        )
    
    @pytest.mark.asyncio
    async def test_get_client_not_found(self, client, mock_registration_service):
        """Test client retrieval when client not found."""
        mock_registration_service.get_client.side_effect = ClientNotFoundError("Client not found")
        
        response = await client.get(
            "/clients/nonexistent-client",
            headers={"Authorization": "Bearer test-access-token"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        response_data = response.json()
        assert response_data["error"] == "client_not_found"
        assert "Client not found" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_get_client_invalid_token(self, client, mock_registration_service):
        """Test client retrieval with invalid token."""
        mock_registration_service.get_client.side_effect = InvalidClientError("Invalid token")
        
        response = await client.get(
            "/clients/test-client-id",
            headers={"Authorization": "Bearer invalid-token"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        response_data = response.json()
        assert response_data["error"] == "invalid_client"
        assert "Invalid token" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_get_client_missing_token(self, client, mock_registration_service):
        """Test client retrieval without authorization token."""
        response = await client.get("/clients/test-client-id")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        response_data = response.json()
        assert response_data["error"] == "invalid_client"
        assert "Authorization header required" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_update_client_success(self, client, mock_registration_service):
        """Test successful client update."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback", "https://example.com/callback2"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
            client_name="Updated Client Name",
        )
        mock_registration_service.update_client.return_value = mock_response
        
        update_data = {
            "client_name": "Updated Client Name",
            "redirect_uris": ["https://example.com/callback", "https://example.com/callback2"]
        }
        
        response = await client.put(
            "/clients/test-client-id",
            json=update_data,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-access-token"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        response_data = response.json()
        assert response_data["client_name"] == "Updated Client Name"
        assert len(response_data["redirect_uris"]) == 2
        
        mock_registration_service.update_client.assert_called_once()
        call_args = mock_registration_service.update_client.call_args
        assert call_args[0][0] == "test-client-id"
        assert call_args[0][1] == "test-access-token"
        assert isinstance(call_args[0][2], ClientUpdateRequest)
    
    @pytest.mark.asyncio
    async def test_update_client_partial(self, client, mock_registration_service):
        """Test partial client update."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE, GrantType.REFRESH_TOKEN],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.update_client.return_value = mock_response
        
        # Only update grant types
        update_data = {
            "grant_types": ["authorization_code", "refresh_token"]
        }
        
        response = await client.put(
            "/clients/test-client-id",
            json=update_data,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-access-token"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        response_data = response.json()
        assert "refresh_token" in response_data["grant_types"]
    
    @pytest.mark.asyncio
    async def test_delete_client_success(self, client, mock_registration_service):
        """Test successful client deletion."""
        mock_registration_service.delete_client.return_value = True
        
        response = await client.delete(
            "/clients/test-client-id",
            headers={"Authorization": "Bearer test-access-token"}
        )
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert response.content == b""
        
        mock_registration_service.delete_client.assert_called_once_with(
            "test-client-id", "test-access-token"
        )
    
    @pytest.mark.asyncio
    async def test_delete_client_not_found(self, client, mock_registration_service):
        """Test client deletion when client not found."""
        mock_registration_service.delete_client.side_effect = ClientNotFoundError("Client not found")
        
        response = await client.delete(
            "/clients/nonexistent-client",
            headers={"Authorization": "Bearer test-access-token"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        response_data = response.json()
        assert response_data["error"] == "client_not_found"


class TestAPIErrorHandling:
    """Test API error handling and edge cases."""
    
    @pytest.fixture
    async def client(self):
        """Create test client."""
        async with create_test_client() as ac:
            yield ac
    
    @pytest.mark.asyncio
    async def test_invalid_json_payload(self, client):
        """Test request with invalid JSON."""
        # Make request with invalid JSON
        response = await client.post(
            "/register",
            content="{ invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "Invalid JSON" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_unsupported_content_type(self, client):
        """Test request with unsupported content type."""
        response = await client.post(
            "/register",
            data="some data",
            headers={"Content-Type": "text/plain"}
        )
        
        assert response.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "Unsupported content type" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_method_not_allowed(self, client):
        """Test method not allowed for endpoint."""
        response = await client.patch("/register")
        
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "Method not allowed" in response_data["error_description"]
    
    @pytest.mark.asyncio
    async def test_route_not_found(self, client):
        """Test request to non-existent route."""
        response = await client.get("/nonexistent")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "Route not found" in response_data["error_description"]


class TestAPIValidation:
    """Test API request validation."""
    
    @pytest.fixture
    async def client(self):
        """Create test client."""
        async with create_test_client() as ac:
            yield ac
    
    @pytest.mark.asyncio
    async def test_register_client_validation_error(self, client):
        """Test client registration with validation errors."""
        # Missing required fields
        request_data = {
            "grant_types": ["authorization_code"]
            # Missing redirect_uris and response_types
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_data = response.json()
        assert response_data["error"] == "invalid_request"
        assert "validation" in response_data["error_description"].lower()
    
    @pytest.mark.asyncio
    async def test_client_id_validation(self, client):
        """Test client ID format validation."""
        # Test with invalid client ID containing special characters
        response = await client.get(
            "/clients/invalid client id!",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_data = response.json()
        assert response_data["error"] == "invalid_request"


class TestAPIContentNegotiation:
    """Test API content negotiation and response formats."""
    
    @pytest.fixture
    async def client(self):
        """Create test client."""
        async with create_test_client() as ac:
            yield ac
    
    @pytest.fixture
    def mock_registration_service(self):
        """Mock the registration service."""
        from src.shared.dependencies import get_registration_service
        from unittest.mock import Mock
        
        mock_service = Mock(spec=ClientRegistrationService)
        app.dependency_overrides[get_registration_service] = lambda: mock_service
        yield mock_service
        # Clean up after test
        app.dependency_overrides.clear()
    
    @pytest.mark.asyncio
    async def test_response_content_type(self, client, mock_registration_service):
        """Test that responses have correct content type."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.register_client.return_value = mock_response
        
        request_data = {
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
        }
        
        response = await client.post(
            "/register",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.headers["content-type"] == "application/json"
        
        # Verify response can be parsed as JSON
        response_data = response.json()
        assert "client_id" in response_data
    
    @pytest.mark.asyncio
    async def test_accept_header_handling(self, client, mock_registration_service):
        """Test handling of Accept header."""
        mock_response = ClientRegistrationResponse(
            client_id="test-client-id",
            client_secret="test-client-secret",
            registration_access_token="test-access-token",
            registration_client_uri="http://test/clients/test-client-id",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_registration_service.get_client.return_value = mock_response
        
        response = await client.get(
            "/clients/test-client-id",
            headers={
                "Authorization": "Bearer test-access-token",
                "Accept": "application/json"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.headers["content-type"] == "application/json"
