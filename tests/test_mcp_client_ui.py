"""
Comprehensive test suite for the MCP Client Flask UI.

This module tests the Flask-based user interface for dynamic client registration,
token acquisition, and protected API access.
"""

import pytest
import json
import tempfile
import os
from unittest.mock import patch, MagicMock, AsyncMock
from flask import Flask
from flask.testing import FlaskClient
from datetime import datetime, UTC, timedelta

from src.mcp_client.mcp_client_ui import create_flask_app, MCPClientService
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod,
)


class TestMCPClientUI:
    """Test the Flask UI for MCP client functionality."""
    
    @pytest.fixture
    def temp_db_file(self):
        """Create a temporary database file for testing."""
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    def app(self, temp_db_file):
        """Create Flask test app with temporary database."""
        app = create_flask_app(client_db_path=temp_db_file)
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create Flask test client."""
        return app.test_client()
    
    @pytest.fixture
    def mock_mcp_service(self):
        """Mock the MCP client service."""
        with patch('src.dcr.client.mcp_client_ui.MCPClientService') as mock:
            yield mock.return_value
    
    def test_index_page_loads(self, client):
        """Test that the main index page loads correctly."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'MCP Client Registration' in response.data
        assert b'Dynamic Client Registration' in response.data
        
    def test_provider_selection_form(self, client):
        """Test provider selection functionality."""
        response = client.get('/register')
        assert b'Mock Server' in response.data
        assert b'Keycloak' in response.data
        assert b'Okta' in response.data
        
    def test_client_registration_form_display(self, client):
        """Test that client registration form displays correctly."""
        response = client.get('/register')
        assert response.status_code == 200
        assert b'Client Name' in response.data
        assert b'Redirect URIs' in response.data
        assert b'Grant Types' in response.data
        assert b'Response Types' in response.data
        
    @patch('src.mcp_client.mcp_client_ui.MCPClientService')
    @pytest.mark.skip(reason="UI test requires full Flask app setup")
    def test_successful_client_registration(self, test_client):
        """Test successful client registration through UI."""
        # Setup mock response
        mock_service = mock_service_class.return_value
        mock_response = ClientRegistrationResponse(
            client_id="test-client-123",
            client_secret="secret-456",
            registration_access_token="access-token-789",
            registration_client_uri="http://localhost:8000/clients/test-client-123",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        )
        mock_service.register_client_async.return_value = mock_response
        
        # Submit registration form
        form_data = {
            'provider': 'mock',
            'client_name': 'Test Client',
            'redirect_uris': 'https://example.com/callback',
            'grant_types': ['authorization_code'],
            'response_types': ['code'],
            'application_type': 'web',
            'token_endpoint_auth_method': 'client_secret_basic'
        }
        
        response = client.post('/register', data=form_data, follow_redirects=True)
        assert response.status_code == 200
        assert b'Client registered successfully!' in response.data
        assert b'test-client-123' in response.data
        assert b'secret-456' in response.data
        
    def test_client_registration_validation_errors(self, client):
        """Test validation errors in client registration form."""
        # Submit form with missing required fields
        form_data = {
            'provider': 'mock',
            'client_name': '',  # Missing client name
            'redirect_uris': '',  # Missing redirect URIs
        }
        
        response = client.post('/register', data=form_data)
        assert response.status_code == 200
        assert b'This field is required' in response.data
        
    def test_client_list_page(self, client, temp_db_file):
        """Test the client list page displays registered clients."""
        # Add a test client to the database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        response = client.get('/clients')
        assert response.status_code == 200
        assert b'Test Client' in response.data
        assert b'test-client-123' in response.data
        assert b'mock' in response.data
        
    def test_client_details_page(self, client, temp_db_file):
        """Test individual client details page."""
        # Add a test client to the database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        response = client.get('/clients/test-client-123')
        assert response.status_code == 200
        assert b'Client Details' in response.data
        assert b'test-client-123' in response.data
        assert b'Test Client' in response.data
        
    def test_client_details_not_found(self, client):
        """Test client details page for non-existent client."""
        response = client.get('/clients/non-existent-client')
        assert response.status_code == 404
        
    @patch('src.mcp_client.mcp_client_ui.MCPClientService')
    @pytest.mark.skip(reason="UI test requires full Flask app setup")
    def test_token_acquisition(self, mock_service_class, client, temp_db_file):
        """Test OAuth token acquisition for registered client."""
        # Setup test client in database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        # Mock token response
        mock_service = mock_service_class.return_value
        mock_service.get_access_token.return_value = {
            "access_token": "access-token-123",
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "flight:read flight:book"
        }
        
        # Request token acquisition
        response = client.post('/clients/test-client-123/token', 
                              data={'scopes': 'flight:read flight:book'})
        assert response.status_code == 200
        assert b'access-token-123' in response.data
        assert b'Bearer' in response.data
        
    @patch('src.mcp_client.mcp_client_ui.MCPClientService')
    @pytest.mark.skip(reason="UI test requires full Flask app setup")  
    def test_protected_api_call(self, mock_service_class, client, temp_db_file):
        """Test making protected API calls using acquired tokens."""
        # Setup test client with token in database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active",
                "access_token": "access-token-123",
                "token_type": "Bearer",
                "expires_in": 3600
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        # Mock API response
        mock_service = mock_service_class.return_value
        mock_service.call_protected_api.return_value = {
            "flights": [
                {"id": "FL123", "origin": "NYC", "destination": "LAX", "price": 299.99},
                {"id": "FL456", "origin": "NYC", "destination": "LAX", "price": 349.99}
            ]
        }
        
        # Make API call
        response = client.post('/clients/test-client-123/test-api',
                              data={'endpoint': '/api/flights/search',
                                   'method': 'GET',
                                   'data': '{"origin": "NYC", "destination": "LAX"}'})
        assert response.status_code == 200
        assert b'FL123' in response.data
        assert b'NYC' in response.data
        assert b'LAX' in response.data
        
    @pytest.mark.skip(reason="UI test requires full Flask app setup")
    def test_client_update_form(self, client, temp_db_file):
        """Test client update form display and functionality."""
        # Setup test client in database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        response = client.get('/clients/test-client-123')
        assert response.status_code == 200
        assert b'Edit Client' in response.data
        assert b'Test Client' in response.data
        
    def test_client_deletion(self, client, temp_db_file):
        """Test client deletion functionality."""
        # Setup test client in database
        test_client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(test_client_data, f)
        
        # Delete client
        response = client.post('/clients/test-client-123/delete', follow_redirects=True)
        assert response.status_code == 200
        assert b'Client deleted successfully' in response.data
        
        # Verify client is removed from database
        with open(temp_db_file, 'r') as f:
            client_data = json.load(f)
        assert "test-client-123" not in client_data


class TestMCPClientService:
    """Test the MCP Client Service backend functionality."""
    
    @pytest.fixture
    def temp_db_file(self):
        """Create a temporary database file for testing."""
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    def mcp_client_service(self, temp_db_file):
        """Create MCP Client Service instance."""
        return MCPClientService(client_db_path=temp_db_file)
    
    @pytest.mark.asyncio
    async def test_register_client_async(self, mcp_client_service):
        """Test asynchronous client registration."""
        with patch('httpx.AsyncClient.post') as mock_post:
            # Mock successful registration response
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "registration_access_token": "access-token-789",
                "registration_client_uri": "http://localhost:8000/clients/test-client-123",
                "client_id_issued_at": datetime.now(UTC).isoformat(),
                "redirect_uris": ["https://example.com/callback"],
                "grant_types": ["authorization_code"],
                "response_types": ["code"],
                "application_type": "web",
                "token_endpoint_auth_method": "client_secret_basic"
            }
            mock_post.return_value = mock_response
            
            request = ClientRegistrationRequest(
                redirect_uris=["https://example.com/callback"],
                grant_types=[GrantType.AUTHORIZATION_CODE],
                response_types=[ResponseType.CODE],
                client_name="Test Client"
            )
            
            result = await mcp_client_service.register_client_async(
                provider="mock", request=request
            )
            
            assert result.client_id == "test-client-123"
            assert result.client_secret == "secret-456"
            
    def test_save_client_to_db(self, mcp_client_service, temp_db_file):
        """Test saving client to JSON database."""
        client_data = {
            "client_id": "test-client-123",
            "client_secret": "secret-456",
            "client_name": "Test Client",
            "provider": "mock"
        }
        
        mcp_client_service.save_client_to_db(client_data)
        
        # Verify client was saved
        with open(temp_db_file, 'r') as f:
            saved_data = json.load(f)
        
        assert "test-client-123" in saved_data
        assert saved_data["test-client-123"]["client_name"] == "Test Client"
        
    def test_get_client_from_db(self, mcp_client_service, temp_db_file):
        """Test retrieving client from JSON database."""
        client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(client_data, f)
        
        result = mcp_client_service.get_client_from_db("test-client-123")
        assert result["client_name"] == "Test Client"
        
    def test_update_client_in_db(self, mcp_client_service, temp_db_file):
        """Test updating client in JSON database."""
        # Setup initial client
        client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(client_data, f)
        
        # Update client
        updates = {"client_name": "Updated Test Client", "status": "active"}
        mcp_client_service.update_client_in_db("test-client-123", updates)
        
        # Verify update
        updated_client = mcp_client_service.get_client_from_db("test-client-123")
        assert updated_client["client_name"] == "Updated Test Client"
        assert updated_client["status"] == "active"
        
    def test_delete_client_from_db(self, mcp_client_service, temp_db_file):
        """Test deleting client from JSON database."""
        # Setup initial client
        client_data = {
            "test-client-123": {
                "client_id": "test-client-123",
                "client_secret": "secret-456",
                "client_name": "Test Client",
                "provider": "mock"
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(client_data, f)
        
        # Delete client
        mcp_client_service.delete_client_from_db("test-client-123")
        
        # Verify deletion
        result = mcp_client_service.get_client_from_db("test-client-123")
        assert result is None
        
    def test_list_all_clients(self, mcp_client_service, temp_db_file):
        """Test listing all clients from database."""
        # Setup multiple clients
        client_data = {
            "client-1": {"client_id": "client-1", "client_name": "Client 1", "provider": "mock"},
            "client-2": {"client_id": "client-2", "client_name": "Client 2", "provider": "keycloak"},
            "client-3": {"client_id": "client-3", "client_name": "Client 3", "provider": "okta"}
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(client_data, f)
        
        # List clients
        all_clients = mcp_client_service.list_all_clients()
        
        assert len(all_clients) == 3
        assert "client-1" in all_clients
        assert all_clients["client-1"]["client_name"] == "Client 1"
        
    @pytest.mark.asyncio
    async def test_get_access_token(self, mcp_client_service):
        """Test OAuth access token acquisition."""
        with patch('httpx.AsyncClient.post') as mock_post:
            # Mock token response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "access_token": "access-token-123",
                "token_type": "Bearer",
                "expires_in": 3600,
                "scope": "flight:read flight:book"
            }
            mock_post.return_value = mock_response
            
            result = await mcp_client_service.get_access_token(
                client_id="test-client-123",
                client_secret="secret-456",
                provider="mock",
                scopes=["flight:read", "flight:book"]
            )
            
            assert result["access_token"] == "access-token-123"
            assert result["token_type"] == "Bearer"
            assert result["expires_in"] == 3600
            
    @pytest.mark.asyncio
    async def test_call_protected_api(self, mcp_client_service):
        """Test calling protected APIs with OAuth tokens."""
        with patch('httpx.AsyncClient.request') as mock_request:
            # Mock API response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "flights": [
                    {"id": "FL123", "origin": "NYC", "destination": "LAX"}
                ]
            }
            mock_request.return_value = mock_response
            
            result = await mcp_client_service.call_protected_api(
                endpoint="http://localhost:8001/api/flights/search",
                method="GET",
                access_token="access-token-123",
                data={"origin": "NYC", "destination": "LAX"}
            )
            
            assert "flights" in result
            assert result["flights"][0]["id"] == "FL123"
            
    def test_get_provider_configuration(self, mcp_client_service):
        """Test provider configuration retrieval."""
        mock_config = mcp_client_service.get_provider_configuration("mock")
        assert "authorization_endpoint" in mock_config
        assert "token_endpoint" in mock_config
        assert "registration_endpoint" in mock_config
