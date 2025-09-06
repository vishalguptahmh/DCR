"""
Comprehensive test suite for Enhanced MCP Server with OAuth API Gateway.

This module tests the MCP server acting as an API gateway with OAuth token validation,
WWW-Authenticate header responses, and protected flight booking APIs.
"""

import pytest
import json
import httpx
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi import status
from fastapi.testclient import TestClient
from datetime import datetime, UTC, timedelta
from datetime import datetime, UTC, timedelta
from jose import jwt

from src.mcp_server.gateway import create_mcp_gateway_app, OAuthTokenValidator
from src.mcp_server.flight_api import (
    FlightBookingAPI, 
    BookingRequest, 
    Flight, 
    Booking,
    FlightSearchRequest
)
from src.auth_server.models.client import ClientRegistrationRequest, ClientRegistrationResponse


class TestMCPGatewayServer:
    """Test the MCP Server as OAuth-protected API Gateway."""
    
    @pytest.fixture
    def app(self):
        """Create FastAPI test app."""
        return create_mcp_gateway_app()
    
    @pytest.fixture
    def client(self, app):
        """Create FastAPI test client."""
        return TestClient(app)
    
    @pytest.fixture
    def valid_jwt_token(self):
        """Create a valid JWT token for testing."""
        return "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0LWNsaWVudCIsImF1ZCI6ImZsaWdodC1hcGkiLCJzY29wZSI6ImZsaWdodDpyZWFkIGZsaWdodDpib29rIiwiaWF0IjoxNjAwMDAwMDAwLCJleHAiOjE2MDAwMDM2MDB9"
    
    @pytest.fixture
    def expired_jwt_token(self):
        """Create an expired JWT token for testing."""
        return "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0LWNsaWVudCIsImF1ZCI6ImZsaWdodC1hcGkiLCJzY29wZSI6ImZsaWdodDpyZWFkIGZsaWdodDpib29rIiwiaWF0IjoxNTAwMDAwMDAwLCJleHAiOjE1MDAwMDM2MDB9"
    
    def test_health_endpoint_public(self, client):
        """Test that health endpoint is publicly accessible."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert "oauth_enabled" in response.json()
        assert "auth_server_metadata_url" in response.json()
        
    def test_oauth_metadata_endpoint(self, client):
        """Test OAuth protected resource metadata endpoint (RFC 9728)."""
        response = client.get("/.well-known/oauth-protected-resource")
        assert response.status_code == 200
        
        metadata = response.json()
        assert "resource" in metadata
        assert "authorization_servers" in metadata
        assert "scopes_supported" in metadata
        assert "bearer_methods_supported" in metadata
        
        # Check required OAuth scopes
        assert "flight:read" in metadata["scopes_supported"]
        assert "flight:book" in metadata["scopes_supported"]
        assert "flight:cancel" in metadata["scopes_supported"]
        
    def test_protected_endpoint_without_token(self, client):
        """Test protected endpoint returns 401 with WWW-Authenticate header."""
        response = client.get("/api/flights/search")
        assert response.status_code == 401
        
        # Check WWW-Authenticate header
        www_auth = response.headers.get("WWW-Authenticate")
        assert www_auth is not None
        assert "Bearer" in www_auth
        assert "realm=" in www_auth
        assert "scope=" in www_auth
        
        # Check response includes metadata URL for client discovery
        response_data = response.json()
        assert "error_description" in response_data["detail"]
        assert "metadata_url" in response_data["detail"]
        
    def test_protected_endpoint_with_invalid_token(self, client):
        """Test protected endpoint with invalid token."""
        headers = {"Authorization": "Bearer invalid-token"}
        response = client.get("/api/flights/search", headers=headers)
        assert response.status_code == 401
        
        www_auth = response.headers.get("WWW-Authenticate")
        assert "error=" in www_auth
        assert "invalid_token" in www_auth
        
    def test_protected_endpoint_with_expired_token(self, client, expired_jwt_token):
        """Test protected endpoint with expired token."""
        with patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token') as mock_validate:
            mock_validate.side_effect = Exception("Token expired")
            
            headers = {"Authorization": f"Bearer {expired_jwt_token}"}
            response = client.get("/api/flights/search", headers=headers)
            assert response.status_code == 401
            
            www_auth = response.headers.get("WWW-Authenticate")
            assert "invalid_token" in www_auth
    
    @patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token')
    def test_protected_endpoint_with_valid_token(self, mock_validate, client, valid_jwt_token):
        """Test protected endpoint with valid token."""
        # Mock token validation
        mock_validate.return_value = {
            "sub": "test-client",
            "aud": "flight-api", 
            "scope": "flight:read flight:book",
            "exp": datetime.now(UTC).timestamp() + 3600
        }
        
        # Mock flight search response
        with patch('src.mcp_server.flight_api.FlightBookingAPI.search_flights') as mock_search:
            mock_search.return_value = [
                Flight(
                    id="FL123",
                    airline="Test Airways",
                    flight_number="TA123",
                    origin="NYC",
                    destination="LAX",
                    departure_time=datetime.now(UTC),
                    arrival_time=datetime.now(UTC) + timedelta(hours=5),
                    price=299.99,
                    available_seats=50,
                    aircraft_type="Boeing 737"
                )
            ]
            
            headers = {"Authorization": f"Bearer {valid_jwt_token}"}
            params = {"origin": "NYC", "destination": "LAX", "departure_date": "2024-12-25"}
            response = client.get("/api/flights/search", headers=headers, params=params)
            
            assert response.status_code == 200
            flights = response.json()["flights"]
            assert len(flights) == 1
            assert flights[0]["id"] == "FL123"
            assert flights[0]["origin"] == "NYC"
            assert flights[0]["destination"] == "LAX"
    
    @patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token')
    def test_protected_endpoint_insufficient_scope(self, mock_validate, client, valid_jwt_token):
        """Test protected endpoint with insufficient scope."""
        # Mock token validation with insufficient scope
        mock_validate.return_value = {
            "sub": "test-client",
            "aud": "flight-api",
            "scope": "flight:read",  # Missing flight:book scope
            "exp": datetime.now(UTC).timestamp() + 3600
        }
        
        headers = {"Authorization": f"Bearer {valid_jwt_token}"}
        booking_data = {
            "flight_id": "FL123",
            "passenger_name": "John Doe",
            "passenger_email": "john@example.com"
        }
        response = client.post("/api/flights/book", headers=headers, json=booking_data)
        
        assert response.status_code == 403
        response_data = response.json()
        assert "insufficient_scope" in response_data["detail"]["error"]
        
        www_auth = response.headers.get("WWW-Authenticate")
        assert "insufficient_scope" in www_auth
        assert "scope=" in www_auth
        
    def test_request_correlation_id_logging(self, client):
        """Test that all requests include correlation IDs for logging."""
        response = client.get("/health")
        
        # Check that correlation ID is included in response headers
        correlation_id = response.headers.get("X-Correlation-ID")
        assert correlation_id is not None
        assert len(correlation_id) > 0
        
    def test_detailed_request_logging(self, client, caplog):
        """Test detailed logging of requests with transaction correlation."""
        import logging
        caplog.set_level(logging.INFO)
        
        response = client.get("/health")
        
        # Check that request details are logged
        assert "Request received" in caplog.text
        assert "GET http://testserver/health" in caplog.text
        
    def test_mcp_streaming_transport_compatibility(self, client):
        """Test MCP streaming HTTP transport compatibility."""
        # Test SSE endpoint for MCP streaming
        response = client.get("/mcp/stream")
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["Content-Type"]
        
    def test_flight_search_with_filters(self, client, valid_jwt_token):
        """Test flight search with various filters."""
        with patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token') as mock_validate:
            mock_validate.return_value = {
                "sub": "test-client",
                "aud": "flight-api",
                "scope": "flight:read",
                "exp": datetime.now(UTC).timestamp() + 3600
            }
            
            with patch('src.mcp_server.flight_api.FlightBookingAPI.search_flights') as mock_search:
                mock_search.return_value = []
                
                headers = {"Authorization": f"Bearer {valid_jwt_token}"}
                params = {
                    "origin": "NYC",
                    "destination": "LAX", 
                    "departure_date": "2024-12-25",
                    "return_date": "2024-12-30",
                    "passengers": 2,
                    "class": "economy"
                }
                response = client.get("/api/flights/search", headers=headers, params=params)
                
                assert response.status_code == 200
                mock_search.assert_called_once()
                
    @patch('src.mcp_server.gateway.OAuthTokenValidator.validate_token')
    def test_flight_booking_flow(self, mock_validate, client, valid_jwt_token):
        """Test complete flight booking flow."""
        mock_validate.return_value = {
            "sub": "test-client",
            "aud": "flight-api",
            "scope": "flight:read flight:book",
            "exp": datetime.now(UTC).timestamp() + 3600
        }
        
        # Mock booking response
        with patch('src.mcp_server.flight_api.FlightBookingAPI.book_flight') as mock_book:
            mock_booking = Booking(
                id="BK123",
                flight_id="FL123",
                passenger_name="John Doe",
                passenger_email="john@example.com",
                booking_status="confirmed",
                booking_reference="ABC123",
                created_at=datetime.now(UTC).isoformat()
            )
            mock_book.return_value = mock_booking
            
            headers = {"Authorization": f"Bearer {valid_jwt_token}"}
            booking_data = {
                "flight_id": "FL123",
                "passenger_name": "John Doe",
                "passenger_email": "john@example.com"
            }
            response = client.post("/api/flights/book", headers=headers, json=booking_data)
            
            assert response.status_code == 200
            booking_result = response.json()
            assert booking_result["id"] == "BK123"
            assert booking_result["booking_reference"] == "ABC123"
            assert booking_result["booking_status"] == "confirmed"


class TestOAuthTokenValidator:
    """Test OAuth token validation functionality."""
    
    @pytest.fixture
    def token_validator(self):
        """Create OAuth token validator instance."""
        return OAuthTokenValidator()
    
    def test_validate_jwt_token(self, token_validator):
        """Test JWT token validation."""
        with patch('jose.jwt.decode') as mock_decode:
            mock_decode.return_value = {
                "sub": "test-client",
                "aud": "flight-api",
                "scope": "flight:read flight:book",
                "exp": datetime.now(UTC).timestamp() + 3600,
                "iat": datetime.now(UTC).timestamp()
            }
            
            token = "valid.jwt.token"
            result = token_validator.validate_token(token)
            
            assert result["sub"] == "test-client"
            assert result["aud"] == "flight-api"
            assert "flight:read" in result["scope"]
            
    def test_validate_opaque_token(self, token_validator):
        """Test opaque token validation through introspection."""
        with patch('httpx.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "active": True,
                "sub": "test-client",
                "aud": "flight-api",
                "scope": "flight:read flight:book",
                "exp": datetime.now(UTC).timestamp() + 3600
            }
            mock_post.return_value = mock_response
            
            token = "opaque-token-12345"
            result = token_validator.validate_token(token)
            
            assert result["active"] is True
            assert result["sub"] == "test-client"
            
    def test_invalid_token_signature(self, token_validator):
        """Test handling of tokens with invalid signatures."""
        with patch('jose.jwt.decode') as mock_decode:
            mock_decode.side_effect = Exception("Invalid signature")
            
            token = "invalid.signature.token"
            with pytest.raises(Exception):
                token_validator.validate_token(token)
                
    def test_expired_token_handling(self, token_validator):
        """Test handling of expired tokens."""
        with patch('jose.jwt.decode') as mock_decode:
            mock_decode.side_effect = Exception("Token expired")
            
            token = "expired.jwt.token"
            with pytest.raises(Exception):
                token_validator.validate_token(token)
                
    def test_token_audience_validation(self, token_validator):
        """Test token audience validation."""
        with patch('jose.jwt.decode') as mock_decode:
            # Mock JWT decode to raise exception for wrong audience  
            mock_decode.side_effect = jwt.JWTError("Invalid audience")
            
            token = "wrong.audience.token"
            with pytest.raises(Exception):
                token_validator.validate_token(token)
    
    def test_scope_validation(self, token_validator):
        """Test scope validation for different operations."""
        # Valid scope for read operation
        assert token_validator.has_required_scope(
            "flight:read flight:book", ["flight:read"]
        )
        
        # Invalid scope for book operation
        assert not token_validator.has_required_scope(
            "flight:read", ["flight:book"]
        )
        
        # Multiple required scopes
        assert token_validator.has_required_scope(
            "flight:read flight:book flight:cancel", 
            ["flight:read", "flight:book"]
        )


class TestFlightBookingAPI:
    """Test the flight booking API functionality."""
    
    @pytest.fixture
    def flight_api(self):
        """Create Flight Booking API instance."""
        return FlightBookingAPI()
    
    def test_search_flights_basic(self, flight_api):
        """Test basic flight search functionality."""
        search_request = FlightSearchRequest(
            origin="NYC",
            destination="LAX",
            departure_date="2024-12-25"
        )
        
        flights = flight_api.search_flights(search_request)
        assert isinstance(flights, list)
        # Should return some mock flights for testing
        
    def test_search_flights_with_filters(self, flight_api):
        """Test flight search with additional filters."""
        search_request = FlightSearchRequest(
            origin="NYC",
            destination="LAX",
            departure_date="2024-12-25",
            return_date="2024-12-30",
            passengers=2,
            class_preference="business"
        )
        
        flights = flight_api.search_flights(search_request)
        assert isinstance(flights, list)
        
    def test_book_flight_success(self, flight_api):
        """Test successful flight booking."""
        booking_request = BookingRequest(
            flight_id="FL001",  # Use existing flight ID
            passenger_name="John Doe",
            passenger_email="john@example.com"
        )
        
        booking = flight_api.book_flight(booking_request)
        assert booking["flight_id"] == "FL001"  # Use the correct flight ID
        assert booking["passenger_name"] == "John Doe"
        assert booking["booking_status"] == "confirmed"
        assert booking["booking_reference"] is not None
        
    def test_book_flight_not_available(self, flight_api):
        """Test booking flight that's not available."""
        booking_request = BookingRequest(
            flight_id="INVALID_FLIGHT",
            passenger_name="John Doe",
            passenger_email="john@example.com"
        )
        
        with pytest.raises(ValueError):
            flight_api.book_flight(booking_request)
            
    def test_cancel_booking_success(self, flight_api):
        """Test successful booking cancellation."""
        # First create a booking
        booking_request = BookingRequest(
            flight_id="FL001",  # Use existing flight ID
            passenger_name="John Doe",
            passenger_email="john@example.com"
        )
        booking = flight_api.book_flight(booking_request)
        
        # Then cancel it
        result = flight_api.cancel_booking(booking["id"])
        assert result["status"] == "cancelled"
        assert result["booking_id"] == booking["id"]
        
    def test_get_booking_details(self, flight_api):
        """Test retrieving booking details."""
        # First create a booking
        booking_request = BookingRequest(
            flight_id="FL001",  # Use existing flight ID
            passenger_name="John Doe",
            passenger_email="john@example.com"
        )
        booking = flight_api.book_flight(booking_request)
        
        # Then retrieve it
        retrieved_booking = flight_api.get_booking(booking["id"])
        assert retrieved_booking["id"] == booking["id"]
        assert retrieved_booking["passenger_name"] == "John Doe"
        
    def test_get_nonexistent_booking(self, flight_api):
        """Test retrieving non-existent booking."""
        with pytest.raises(ValueError):
            flight_api.get_booking("INVALID_BOOKING_ID")
            
    def test_flight_availability_check(self, flight_api):
        """Test checking flight availability."""
        # Check existing flight
        assert flight_api.is_flight_available("FL001") is True
        
        # Check non-existent flight
        assert flight_api.is_flight_available("INVALID_FLIGHT") is False
        
    def test_passenger_validation(self, flight_api):
        """Test passenger information validation."""
        # Valid passenger info
        booking_request = BookingRequest(
            flight_id="FL123",
            passenger_name="John Doe",
            passenger_email="john@example.com"
        )
        assert flight_api.validate_passenger_info(booking_request) is True
        
        # Invalid email
        booking_request.passenger_email = "invalid-email"
        assert flight_api.validate_passenger_info(booking_request) is False
        
        # Empty name
        booking_request.passenger_name = ""
        assert flight_api.validate_passenger_info(booking_request) is False
