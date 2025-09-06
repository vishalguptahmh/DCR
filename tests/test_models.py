"""
Comprehensive unit tests for Dynamic Client Registration models.

These tests cover all RFC 7591 compliant models and data structures
used in the DCR implementation.
"""

import pytest
from typing import List, Optional
from datetime import datetime, timedelta, UTC
from pydantic import ValidationError

from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientMetadata,
    ClientUpdateRequest,
    TokenEndpointAuthMethod,
    GrantType,
    ResponseType,
    ApplicationType,
)


class TestClientMetadata:
    """Test cases for ClientMetadata model."""
    
    def test_valid_client_metadata_creation(self):
        """Test creating valid client metadata."""
        metadata = ClientMetadata(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC
        )
        
        assert metadata.client_name == "Test Application"
        assert str(metadata.redirect_uris[0]) == "https://example.com/callback"
        assert metadata.grant_types == [GrantType.AUTHORIZATION_CODE]
        assert metadata.response_types == [ResponseType.CODE]
        assert metadata.application_type == ApplicationType.WEB
        assert metadata.token_endpoint_auth_method == TokenEndpointAuthMethod.CLIENT_SECRET_BASIC
    
    def test_client_metadata_with_optional_fields(self):
        """Test client metadata with all optional fields."""
        metadata = ClientMetadata(
            client_name="Full Featured App",
            redirect_uris=["https://example.com/callback", "https://example.com/callback2"],
            grant_types=[GrantType.AUTHORIZATION_CODE, GrantType.REFRESH_TOKEN],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_POST,
            scope="openid profile email",
            contacts=["admin@example.com", "support@example.com"],
            logo_uri="https://example.com/logo.png",
            client_uri="https://example.com",
            policy_uri="https://example.com/policy",
            tos_uri="https://example.com/terms",
            jwks_uri="https://example.com/jwks",
            software_id="software-123",
            software_version="1.0.0"
        )
        
        assert len(metadata.redirect_uris) == 2
        assert len(metadata.grant_types) == 2
        assert metadata.scope == "openid profile email"
        assert len(metadata.contacts) == 2
        assert metadata.software_id == "software-123"
    
    def test_invalid_redirect_uri_format(self):
        """Test validation of redirect URI format."""
        with pytest.raises(ValidationError):
            ClientMetadata(
                client_name="Test App",
                redirect_uris=["invalid-uri"],
                grant_types=[GrantType.AUTHORIZATION_CODE],
                response_types=[ResponseType.CODE],
                application_type=ApplicationType.WEB
            )
    
    def test_empty_redirect_uris(self):
        """Test validation when redirect_uris is empty."""
        with pytest.raises(ValidationError):
            ClientMetadata(
                client_name="Test App",
                redirect_uris=[],
                grant_types=[GrantType.AUTHORIZATION_CODE],
                response_types=[ResponseType.CODE],
                application_type=ApplicationType.WEB
            )
    
    def test_incompatible_grant_and_response_types(self):
        """Test validation of incompatible grant and response types."""
        # This should be validated at the business logic level
        metadata = ClientMetadata(
            client_name="Test App",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.CLIENT_CREDENTIALS],  # Doesn't require redirect_uri
            response_types=[ResponseType.CODE],  # Requires redirect_uri
            application_type=ApplicationType.WEB
        )
        # Model creation succeeds, validation happens in business logic
        assert metadata.grant_types == [GrantType.CLIENT_CREDENTIALS]


class TestClientRegistrationRequest:
    """Test cases for ClientRegistrationRequest model."""
    
    def test_valid_registration_request(self):
        """Test creating a valid registration request."""
        request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC
        )
        
        assert request.client_name == "Test Application"
        assert isinstance(request, ClientMetadata)  # Inherits from ClientMetadata
    
    def test_registration_request_with_initial_access_token(self):
        """Test registration request with initial access token."""
        request = ClientRegistrationRequest(
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB,
            initial_access_token="initial-token-123"
        )
        
        assert request.initial_access_token == "initial-token-123"
    
    def test_registration_request_minimal_fields(self):
        """Test registration request with minimal required fields."""
        request = ClientRegistrationRequest(
            redirect_uris=["https://example.com/callback"]
        )
        
        assert request.redirect_uris is not None
        assert str(request.redirect_uris[0]) == "https://example.com/callback"
        # Other fields should have defaults or be optional


class TestClientRegistrationResponse:
    """Test cases for ClientRegistrationResponse model."""
    
    def test_valid_registration_response(self):
        """Test creating a valid registration response."""
        response = ClientRegistrationResponse(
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
            token_endpoint_auth_method=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC
        )
        
        assert response.client_id == "client-123"
        assert response.client_secret == "secret-456"
        assert response.registration_access_token == "reg-token-789"
        assert str(response.registration_client_uri) == "https://provider.com/clients/client-123"
        assert response.client_id_issued_at is not None
        assert response.client_secret_expires_at is not None
    
    def test_registration_response_without_expiration(self):
        """Test registration response without client secret expiration."""
        response = ClientRegistrationResponse(
            client_id="client-123",
            client_secret="secret-456",
            registration_access_token="reg-token-789",
            registration_client_uri="https://provider.com/clients/client-123",
            client_id_issued_at=datetime.now(UTC),
            client_secret_expires_at=0,  # 0 indicates no expiration
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"]
        )
        
        assert response.client_secret_expires_at == 0
    
    def test_registration_response_inherits_metadata(self):
        """Test that registration response inherits client metadata."""
        response = ClientRegistrationResponse(
            client_id="client-123",
            client_name="Test Application",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE]
        )
        
        assert isinstance(response, ClientMetadata)
        assert response.client_name == "Test Application"


class TestClientUpdateRequest:
    """Test cases for ClientUpdateRequest model."""
    
    def test_valid_update_request(self):
        """Test creating a valid client update request."""
        request = ClientUpdateRequest(
            client_name="Updated Application Name",
            redirect_uris=["https://newdomain.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE, GrantType.REFRESH_TOKEN],
            scope="openid profile email"
        )
        
        assert request.client_name == "Updated Application Name"
        assert str(request.redirect_uris[0]) == "https://newdomain.com/callback"
        assert GrantType.REFRESH_TOKEN in request.grant_types
        assert request.scope == "openid profile email"
    
    def test_partial_update_request(self):
        """Test update request with only some fields."""
        request = ClientUpdateRequest(
            client_name="New Name Only"
        )
        
        assert request.client_name == "New Name Only"
        assert request.redirect_uris is None
        assert request.grant_types is None


class TestEnumValidations:
    """Test cases for enum validations."""
    
    def test_grant_type_enum_values(self):
        """Test all valid grant type enum values."""
        valid_grants = [
            GrantType.AUTHORIZATION_CODE,
            GrantType.IMPLICIT,
            GrantType.PASSWORD,
            GrantType.CLIENT_CREDENTIALS,
            GrantType.REFRESH_TOKEN,
            GrantType.JWT_BEARER,
            GrantType.SAML2_BEARER
        ]
        
        for grant in valid_grants:
            metadata = ClientMetadata(
                redirect_uris=["https://example.com/callback"],
                grant_types=[grant]
            )
            assert grant in metadata.grant_types
    
    def test_response_type_enum_values(self):
        """Test all valid response type enum values."""
        valid_responses = [
            ResponseType.CODE,
            ResponseType.TOKEN,
            ResponseType.ID_TOKEN,
            ResponseType.CODE_TOKEN,
            ResponseType.CODE_ID_TOKEN,
            ResponseType.TOKEN_ID_TOKEN,
            ResponseType.CODE_TOKEN_ID_TOKEN
        ]
        
        for response in valid_responses:
            metadata = ClientMetadata(
                redirect_uris=["https://example.com/callback"],
                response_types=[response]
            )
            assert response in metadata.response_types
    
    def test_application_type_enum_values(self):
        """Test all valid application type enum values."""
        for app_type in [ApplicationType.WEB, ApplicationType.NATIVE]:
            metadata = ClientMetadata(
                redirect_uris=["https://example.com/callback"],
                application_type=app_type
            )
            assert metadata.application_type == app_type
    
    def test_token_endpoint_auth_method_enum_values(self):
        """Test all valid token endpoint auth method enum values."""
        valid_methods = [
            TokenEndpointAuthMethod.CLIENT_SECRET_POST,
            TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
            TokenEndpointAuthMethod.CLIENT_SECRET_JWT,
            TokenEndpointAuthMethod.PRIVATE_KEY_JWT,
            TokenEndpointAuthMethod.NONE
        ]
        
        for method in valid_methods:
            metadata = ClientMetadata(
                redirect_uris=["https://example.com/callback"],
                token_endpoint_auth_method=method
            )
            assert metadata.token_endpoint_auth_method == method


class TestModelSerialization:
    """Test cases for model serialization and deserialization."""
    
    def test_client_metadata_serialization(self):
        """Test serializing client metadata to dict."""
        metadata = ClientMetadata(
            client_name="Test App",
            redirect_uris=["https://example.com/callback"],
            grant_types=[GrantType.AUTHORIZATION_CODE],
            response_types=[ResponseType.CODE],
            application_type=ApplicationType.WEB
        )
        
        data = metadata.model_dump()
        assert data["client_name"] == "Test App"
        assert data["redirect_uris"] == ["https://example.com/callback"]
        assert data["grant_types"] == ["authorization_code"]
        assert data["response_types"] == ["code"]
        assert data["application_type"] == "web"
    
    def test_client_registration_response_serialization(self):
        """Test serializing registration response to dict."""
        response = ClientRegistrationResponse(
            client_id="client-123",
            client_secret="secret-456",
            client_name="Test App",
            redirect_uris=["https://example.com/callback"]
        )
        
        data = response.model_dump()
        assert data["client_id"] == "client-123"
        assert data["client_secret"] == "secret-456"
        assert data["client_name"] == "Test App"
    
    def test_model_deserialization_from_dict(self):
        """Test creating models from dictionary data."""
        data = {
            "client_name": "Test App",
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "application_type": "web"
        }
        
        metadata = ClientMetadata(**data)
        assert metadata.client_name == "Test App"
        assert metadata.grant_types == [GrantType.AUTHORIZATION_CODE]
