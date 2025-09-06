"""
Comprehensive unit tests for Dynamic Client Registration service.

These tests cover the core DCR functionality including client registration,
retrieval, updates, and deletion following RFC 7591 specifications.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta, UTC
from typing import Dict, Any, Optional

from src.shared.registration import (
    ClientRegistrationService,
    ClientRegistrationError,
    ClientNotFoundError,
    InvalidClientError,
    InvalidRequestError,
)
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod,
)
from src.auth_server.base import IdentityProvider


class TestClientRegistrationService:
    """Test cases for ClientRegistrationService."""
    
    @pytest.fixture
    def mock_provider(self):
        """Create a mock identity provider."""
        provider = AsyncMock(spec=IdentityProvider)
        provider.name = "test-provider"
        provider.supports_dcr = True
        return provider
    
    @pytest.fixture
    def registration_service(self, mock_provider):
        """Create a registration service with mock provider."""
        return ClientRegistrationService(provider=mock_provider)
    
    @pytest.fixture
    def valid_registration_request(self):
        """Create a valid registration request."""
        return ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
            scope="openid profile email"
        )
    
    @pytest.mark.asyncio
    async def test_register_client_success(self, registration_service, valid_registration_request, mock_provider):
        """Test successful client registration."""
        # Mock provider response
        expected_response = ClientRegistrationResponse(
            client_id="client-123",
            client_secret="secret-456",
            registration_access_token="reg-token-789",
            registration_client_uri="https://provider.com/clients/client-123",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
            scope="openid profile email"
        )
        
        mock_provider.register_client.return_value = expected_response
        
        # Perform registration
        response = await registration_service.register_client(valid_registration_request)
        
        # Assertions
        assert response.client_id == "client-123"
        assert response.client_secret == "secret-456"
        assert response.registration_access_token == "reg-token-789"
        assert response.client_name == "Test Application"
        
        # Verify provider was called with correct parameters
        mock_provider.register_client.assert_called_once_with(valid_registration_request)
    
    @pytest.mark.asyncio
    async def test_register_client_with_initial_access_token(self, registration_service, mock_provider):
        """Test client registration with initial access token."""
        request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            initial_access_token="initial-token-123"
        )
        
        expected_response = ClientRegistrationResponse(
            client_id="client-456",
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"]
        )
        
        mock_provider.register_client.return_value = expected_response
        
        response = await registration_service.register_client(request)
        
        assert response.client_id == "client-456"
        mock_provider.register_client.assert_called_once_with(request)
    
    @pytest.mark.asyncio
    async def test_register_client_invalid_request(self, registration_service, mock_provider):
        """Test client registration with invalid request data."""
        # Create request that passes Pydantic validation but fails business logic
        invalid_request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE]
        )
        
        # Manually set empty redirect_uris to bypass Pydantic validation
        invalid_request.redirect_uris = []
        
        # Should raise validation error in business logic
        with pytest.raises(InvalidRequestError) as exc_info:
            await registration_service.register_client(invalid_request)
        
        assert "redirect_uris" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_register_client_provider_error(self, registration_service, valid_registration_request, mock_provider):
        """Test client registration when provider returns error."""
        # Mock provider to raise an error
        mock_provider.register_client.side_effect = ClientRegistrationError("Provider error")
        
        with pytest.raises(ClientRegistrationError) as exc_info:
            await registration_service.register_client(valid_registration_request)
        
        assert "Provider error" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_client_success(self, registration_service, mock_provider):
        """Test successful client retrieval."""
        client_id = "client-123"
        registration_token = "reg-token-789"
        
        expected_client = ClientRegistrationResponse(
            client_id=client_id,
            client_secret="secret-456",
            registration_access_token=registration_token,
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"]
        )
        
        mock_provider.get_client.return_value = expected_client
        
        response = await registration_service.get_client(client_id, registration_token)
        
        assert response.client_id == client_id
        assert response.client_name == "Test Application"
        mock_provider.get_client.assert_called_once_with(client_id, registration_token)
    
    @pytest.mark.asyncio
    async def test_get_client_not_found(self, registration_service, mock_provider):
        """Test client retrieval when client doesn't exist."""
        client_id = "nonexistent-client"
        registration_token = "invalid-token"
        
        mock_provider.get_client.side_effect = ClientNotFoundError("Client not found")
        
        with pytest.raises(ClientNotFoundError):
            await registration_service.get_client(client_id, registration_token)
    
    @pytest.mark.asyncio
    async def test_get_client_invalid_token(self, registration_service, mock_provider):
        """Test client retrieval with invalid registration token."""
        client_id = "client-123"
        invalid_token = "invalid-token"
        
        mock_provider.get_client.side_effect = InvalidClientError("Invalid registration token")
        
        with pytest.raises(InvalidClientError):
            await registration_service.get_client(client_id, invalid_token)
    
    @pytest.mark.asyncio
    async def test_update_client_success(self, registration_service, mock_provider):
        """Test successful client update."""
        client_id = "client-123"
        registration_token = "reg-token-789"
        
        update_request = ClientUpdateRequest(
            client_name="Updated Application Name",
            redirect_uris=["https://newdomain.com/callback"],
            scope="openid profile email address"
        )
        
        updated_client = ClientRegistrationResponse(
            client_id=client_id,
            client_secret="secret-456",
            registration_access_token=registration_token,
            client_name="Updated Application Name",
            redirect_uris=["https://newdomain.com/callback"],
            scope="openid profile email address"
        )
        
        mock_provider.update_client.return_value = updated_client
        
        response = await registration_service.update_client(
            client_id, registration_token, update_request
        )
        
        assert response.client_id == client_id
        assert response.client_name == "Updated Application Name"
        assert str(response.redirect_uris[0]) == "https://newdomain.com/callback"
        assert response.scope == "openid profile email address"
        
        mock_provider.update_client.assert_called_once_with(
            client_id, registration_token, update_request
        )
    
    @pytest.mark.asyncio
    async def test_update_client_partial_update(self, registration_service, mock_provider):
        """Test partial client update (only some fields)."""
        client_id = "client-123"
        registration_token = "reg-token-789"
        
        # Update only the client name
        update_request = ClientUpdateRequest(
            client_name="New Name Only"
        )
        
        updated_client = ClientRegistrationResponse(
            client_id=client_id,
            client_secret="secret-456",
            registration_access_token=registration_token,
            client_name="New Name Only",
            redirect_uris=["https://example.com/callback"]  # Unchanged
        )
        
        mock_provider.update_client.return_value = updated_client
        
        response = await registration_service.update_client(
            client_id, registration_token, update_request
        )
        
        assert response.client_name == "New Name Only"
        assert str(response.redirect_uris[0]) == "https://example.com/callback"
    
    @pytest.mark.asyncio
    async def test_update_client_not_found(self, registration_service, mock_provider):
        """Test client update when client doesn't exist."""
        client_id = "nonexistent-client"
        registration_token = "reg-token-789"
        update_request = ClientUpdateRequest(client_name="New Name")
        
        mock_provider.update_client.side_effect = ClientNotFoundError("Client not found")
        
        with pytest.raises(ClientNotFoundError):
            await registration_service.update_client(
                client_id, registration_token, update_request
            )
    
    @pytest.mark.asyncio
    async def test_delete_client_success(self, registration_service, mock_provider):
        """Test successful client deletion."""
        client_id = "client-123"
        registration_token = "reg-token-789"
        
        mock_provider.delete_client.return_value = True
        
        result = await registration_service.delete_client(client_id, registration_token)
        
        assert result is True
        mock_provider.delete_client.assert_called_once_with(client_id, registration_token)
    
    @pytest.mark.asyncio
    async def test_delete_client_not_found(self, registration_service, mock_provider):
        """Test client deletion when client doesn't exist."""
        client_id = "nonexistent-client"
        registration_token = "reg-token-789"
        
        mock_provider.delete_client.side_effect = ClientNotFoundError("Client not found")
        
        with pytest.raises(ClientNotFoundError):
            await registration_service.delete_client(client_id, registration_token)
    
    @pytest.mark.asyncio
    async def test_validate_registration_request_valid(self, registration_service, valid_registration_request):
        """Test validation of valid registration request."""
        # Should not raise any exception
        registration_service.validate_registration_request(valid_registration_request)
    
    @pytest.mark.asyncio
    async def test_validate_registration_request_invalid_grant_response_combination(self, registration_service):
        """Test validation with invalid grant type and response type combination."""
        invalid_request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.CLIENT_CREDENTIALS],  # Doesn't require redirect URI
            response_types=[ResponseType.CODE]  # Requires redirect URI
        )
        
        with pytest.raises(InvalidRequestError) as exc_info:
            registration_service.validate_registration_request(invalid_request)
        
        assert "incompatible" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_validate_registration_request_missing_redirect_uris_for_code_flow(self, registration_service):
        """Test validation when redirect URIs are missing for authorization code flow."""
        invalid_request = ClientRegistrationRequest(
            client_name="Test Application",
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE]
            # Missing redirect_uris
        )
        
        with pytest.raises(InvalidRequestError) as exc_info:
            registration_service.validate_registration_request(invalid_request)
        
        assert "redirect_uris" in str(exc_info.value)


class TestClientRegistrationServiceEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.fixture
    def mock_provider(self):
        """Create a mock identity provider."""
        provider = AsyncMock(spec=IdentityProvider)
        provider.name = "test-provider"
        provider.supports_dcr = True
        return provider
    
    @pytest.fixture
    def registration_service(self, mock_provider):
        """Create a registration service with mock provider."""
        return ClientRegistrationService(provider=mock_provider)
    
    @pytest.mark.asyncio
    async def test_register_client_with_unsupported_provider(self):
        """Test registration with provider that doesn't support DCR."""
        unsupported_provider = AsyncMock(spec=IdentityProvider)
        unsupported_provider.name = "unsupported-provider"
        unsupported_provider.supports_dcr = False
        
        service = ClientRegistrationService(provider=unsupported_provider)
        
        request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"]
        )
        
        with pytest.raises(ClientRegistrationError) as exc_info:
            await service.register_client(request)
        
        assert "does not support" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_register_client_with_multiple_redirect_uris(self, registration_service, mock_provider):
        """Test registration with multiple redirect URIs."""
        request = ClientRegistrationRequest(
            client_name="Multi-URI Application",
            redirect_uris=[
                "https://example.com/callback",
                "https://example.com/callback2",
                "https://app.example.com/auth"
            ],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE]
        )
        
        expected_response = ClientRegistrationResponse(
            client_id="client-multi-123",
            client_secret="secret-multi-456",
            client_name="Multi-URI Application",
            redirect_uris=[
                "https://example.com/callback",
                "https://example.com/callback2", 
                "https://app.example.com/auth"
            ]
        )
        
        mock_provider.register_client.return_value = expected_response
        
        response = await registration_service.register_client(request)
        
        assert len(response.redirect_uris) == 3
        assert response.client_name == "Multi-URI Application"
    
    @pytest.mark.asyncio
    async def test_register_native_application(self, registration_service, mock_provider):
        """Test registration of native application."""
        request = ClientRegistrationRequest(
            client_name="Native Mobile App",
            redirect_uris=["app://callback"],  # Custom scheme for native app
            application_type=ApplicationType.NATIVE,
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            token_endpoint_auth_method=TokenEndpointAuthMethod.NONE
        )
        
        expected_response = ClientRegistrationResponse(
            client_id="native-client-123",
            client_name="Native Mobile App",
            redirect_uris=["app://callback"],
            application_type=ApplicationType.NATIVE,
            token_endpoint_auth_method=TokenEndpointAuthMethod.NONE
        )
        
        mock_provider.register_client.return_value = expected_response
        
        response = await registration_service.register_client(request)
        
        assert response.client_id == "native-client-123"
        assert response.application_type == ApplicationType.NATIVE
        assert response.token_endpoint_auth_method == TokenEndpointAuthMethod.NONE
    
    @pytest.mark.asyncio
    async def test_register_client_with_jwt_auth(self, registration_service, mock_provider):
        """Test registration with JWT authentication method."""
        request = ClientRegistrationRequest(
            client_name="JWT Auth Application",
            redirect_uris=["https://secure.example.com/callback"],
            token_endpoint_auth_method=TokenEndpointAuthMethod.PRIVATE_KEY_JWT,
            jwks_uri="https://secure.example.com/jwks"
        )
        
        expected_response = ClientRegistrationResponse(
            client_id="jwt-client-123",
            client_name="JWT Auth Application",
            redirect_uris=["https://secure.example.com/callback"],
            token_endpoint_auth_method=TokenEndpointAuthMethod.PRIVATE_KEY_JWT,
            jwks_uri="https://secure.example.com/jwks"
        )
        
        mock_provider.register_client.return_value = expected_response
        
        response = await registration_service.register_client(request)
        
        assert response.token_endpoint_auth_method == TokenEndpointAuthMethod.PRIVATE_KEY_JWT
        assert str(response.jwks_uri) == "https://secure.example.com/jwks"


class TestClientRegistrationServiceIntegration:
    """Integration-style tests with more realistic scenarios."""
    
    @pytest.fixture
    def mock_provider(self):
        """Create a more realistic mock provider with state."""
        provider = AsyncMock(spec=IdentityProvider)
        provider.name = "keycloak"
        provider.supports_dcr = True
        
        # Simulate a client registry
        provider._clients = {}
        
        async def register_client_impl(request):
            client_id = f"client-{len(provider._clients) + 1}"
            client_secret = f"secret-{client_id}"
            registration_token = f"reg-token-{client_id}"
            
            client_data = ClientRegistrationResponse(
                client_id=client_id,
                client_secret=client_secret,
                registration_access_token=registration_token,
                registration_client_uri=f"https://keycloak.example.com/clients/{client_id}",
                client_id_issued_at=datetime.now(UTC),
                client_secret_expires_at=datetime.now(UTC) + timedelta(days=30),
                **request.model_dump(exclude_none=True)
            )
            
            provider._clients[client_id] = client_data
            return client_data
        
        async def get_client_impl(client_id, registration_token):
            if client_id not in provider._clients:
                raise ClientNotFoundError(f"Client {client_id} not found")
            
            client = provider._clients[client_id]
            if client.registration_access_token != registration_token:
                raise InvalidClientError("Invalid registration token")
            
            return client
        
        async def update_client_impl(client_id, registration_token, update_request):
            client = await get_client_impl(client_id, registration_token)
            
            # Apply updates
            update_data = update_request.model_dump(exclude_none=True)
            client_data = client.model_dump()
            client_data.update(update_data)
            
            updated_client = ClientRegistrationResponse(**client_data)
            provider._clients[client_id] = updated_client
            return updated_client
        
        async def delete_client_impl(client_id, registration_token):
            await get_client_impl(client_id, registration_token)  # Validate
            del provider._clients[client_id]
            return True
        
        provider.register_client.side_effect = register_client_impl
        provider.get_client.side_effect = get_client_impl
        provider.update_client.side_effect = update_client_impl
        provider.delete_client.side_effect = delete_client_impl
        
        return provider
    
    @pytest.fixture
    def registration_service(self, mock_provider):
        """Create a registration service with realistic mock provider."""
        return ClientRegistrationService(provider=mock_provider)
    
    @pytest.mark.asyncio
    async def test_full_client_lifecycle(self, registration_service):
        """Test complete client lifecycle: register, get, update, delete."""
        # 1. Register client
        registration_request = ClientRegistrationRequest(
            client_name="Full Lifecycle Test App",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE, GrantType.REFRESH_TOKEN],
            response_types=[ResponseType.CODE],
            scope="openid profile email"
        )
        
        registered_client = await registration_service.register_client(registration_request)
        
        assert registered_client.client_id is not None
        assert registered_client.client_secret is not None
        assert registered_client.registration_access_token is not None
        assert registered_client.client_name == "Full Lifecycle Test App"
        
        client_id = registered_client.client_id
        reg_token = registered_client.registration_access_token
        
        # 2. Retrieve client
        retrieved_client = await registration_service.get_client(client_id, reg_token)
        
        assert retrieved_client.client_id == client_id
        assert retrieved_client.client_name == "Full Lifecycle Test App"
        assert retrieved_client.scope == "openid profile email"
        
        # 3. Update client
        update_request = ClientUpdateRequest(
            client_name="Updated Lifecycle Test App",
            scope="openid profile email address phone"
        )
        
        updated_client = await registration_service.update_client(
            client_id, reg_token, update_request
        )
        
        assert updated_client.client_id == client_id
        assert updated_client.client_name == "Updated Lifecycle Test App"
        assert updated_client.scope == "openid profile email address phone"
        # redirect_uris should remain unchanged
        assert str(updated_client.redirect_uris[0]) == "https://example.com/callback"
        
        # 4. Delete client
        deletion_result = await registration_service.delete_client(client_id, reg_token)
        
        assert deletion_result is True
        
        # 5. Verify client is deleted
        with pytest.raises(ClientNotFoundError):
            await registration_service.get_client(client_id, reg_token)
