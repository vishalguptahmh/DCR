"""
Enhanced MCP Server as OAuth-protected API Gateway.

This module implements the MCP server as an API gateway with:
- OAuth 2.1 token validation (JWT and opaque tokens)
- WWW-Authenticate header responses per RFC 6750
- Protected flight booking APIs with scope enforcement
- Request correlation IDs and detailed logging
- MCP streaming HTTP transport compatibility
"""

import uuid
import logging
import json
from jose import jwt
import httpx
from datetime import datetime, UTC
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import quote

from fastapi import FastAPI, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from src.mcp_server.flight_api import FlightBookingAPI, FlightSearchRequest

logger = logging.getLogger(__name__)


class OAuthTokenValidator:
    """OAuth token validator supporting both JWT and opaque tokens."""
    
    def __init__(self):
        """Initialize token validator."""
        self.jwt_secret = "your-jwt-secret-key"  # In production, use proper key management
        self.jwt_algorithm = "HS256"
        self.audience = "flight-api"
        self.introspection_endpoint = "http://localhost:8002/oauth/introspect"
    
    def validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate OAuth access token (JWT or opaque).
        
        Args:
            token: OAuth access token
            
        Returns:
            dict: Token claims/introspection result
            
        Raises:
            Exception: If token is invalid or expired
        """
        # Try JWT validation first
        try:
            return self._validate_jwt_token(token)
        except Exception as jwt_error:
            logger.debug(f"JWT validation failed: {jwt_error}")
            
            # Fallback to opaque token introspection
            try:
                return self._validate_opaque_token(token)
            except Exception as introspect_error:
                logger.error(f"Token validation failed: {introspect_error}")
                raise Exception("Invalid or expired token")
    
    def _validate_jwt_token(self, token: str) -> Dict[str, Any]:
        """Validate JWT access token."""
        try:
            # Decode and validate JWT
            payload = jwt.decode(
                token,
                self.jwt_secret,
                algorithms=[self.jwt_algorithm],
                audience=self.audience
            )
            
            # Check expiration
            exp = payload.get('exp')
            if exp and datetime.now(UTC).timestamp() > exp:
                raise Exception("Token expired")
            
            logger.debug(f"JWT token validated for subject: {payload.get('sub')}")
            return payload
            
        except jwt.InvalidTokenError as e:
            raise Exception(f"Invalid JWT token: {e}")
    
    def _validate_opaque_token(self, token: str) -> Dict[str, Any]:
        """Validate opaque token via introspection."""
        try:
            # Make introspection request
            introspection_data = {"token": token}
            
            response = httpx.post(
                self.introspection_endpoint,
                data=introspection_data,
                timeout=10.0
            )
            response.raise_for_status()
            
            introspection_result = response.json()
            
            # Check if token is active
            if not introspection_result.get("active", False):
                raise Exception("Token is not active")
            
            logger.debug(f"Opaque token validated for subject: {introspection_result.get('sub')}")
            return introspection_result
            
        except httpx.HTTPStatusError as e:
            raise Exception(f"Token introspection failed: {e.response.status_code}")
        except Exception as e:
            raise Exception(f"Token introspection error: {e}")
    
    def has_required_scope(self, token_scope: str, required_scopes: List[str]) -> bool:
        """
        Check if token has required scopes.
        
        Args:
            token_scope: Space-separated scopes from token
            required_scopes: List of required scopes
            
        Returns:
            bool: True if all required scopes are present
        """
        if not token_scope:
            return False
        
        available_scopes = set(token_scope.split())
        required_scopes_set = set(required_scopes)
        
        return required_scopes_set.issubset(available_scopes)


class CorrelationIDMiddleware:
    """Middleware to add correlation IDs to requests for logging."""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, request: Request, call_next):
        # Generate correlation ID
        correlation_id = str(uuid.uuid4())
        
        # Add correlation ID to request state
        request.state.correlation_id = correlation_id
        
        # Process request
        response = await call_next(request)
        
        # Add correlation ID to response headers
        response.headers["x-correlation-id"] = correlation_id
        
        return response


def create_mcp_gateway_app() -> FastAPI:
    """
    Create FastAPI application for MCP gateway server.
    
    Returns:
        FastAPI: Configured FastAPI application
    """
    app = FastAPI(
        title="MCP Flight Booking Gateway",
        description="OAuth 2.1 protected MCP server for flight booking operations",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5000"],  # React/Flask UIs
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add correlation ID middleware
    app.middleware("http")(CorrelationIDMiddleware(app))
    
    # Initialize components
    token_validator = OAuthTokenValidator()
    flight_api = FlightBookingAPI()
    security = HTTPBearer(auto_error=False)
    
    # Request logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = datetime.now(UTC)
        correlation_id = getattr(request.scope, "correlation_id", "unknown")
        
        logger.info(f"[{correlation_id}] Request received: {request.method} {request.url}")
        
        response = await call_next(request)
        
        process_time = (datetime.now(UTC) - start_time).total_seconds()
        logger.info(f"[{correlation_id}] Request completed: {response.status_code} ({process_time:.3f}s)")
        
        return response
    
    def get_current_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
        """
        Dependency to validate and extract current OAuth token.
        
        Args:
            credentials: HTTP Bearer credentials
            
        Returns:
            dict: Token claims/introspection result
            
        Raises:
            HTTPException: If token is missing or invalid
        """
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": "invalid_request",
                    "error_description": "Missing Authorization header",
                    "metadata_url": "http://localhost:8000/.well-known/oauth-authorization-server"
                },
                headers=create_www_authenticate_header()
            )
        
        try:
            token_data = token_validator.validate_token(credentials.credentials)
            logger.debug(f"Token validated for subject: {token_data.get('sub')}")
            return token_data
        except Exception as e:
            logger.warning(f"Token validation failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": "invalid_token",
                    "error_description": str(e),
                    "metadata_url": "http://localhost:8000/.well-known/oauth-authorization-server"
                },
                headers=create_www_authenticate_header("invalid_token")
            )
    
    def require_scopes(required_scopes: List[str]):
        """
        Dependency to enforce OAuth scope requirements.
        
        Args:
            required_scopes: List of required OAuth scopes
            
        Returns:
            function: Dependency function
        """
        def _check_scopes(token_data: Dict[str, Any] = Depends(get_current_token)) -> Dict[str, Any]:
            token_scope = token_data.get("scope", "")
            
            if not token_validator.has_required_scope(token_scope, required_scopes):
                logger.warning(f"Insufficient scope. Required: {required_scopes}, Available: {token_scope}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "error": "insufficient_scope",
                        "error_description": f"Required scopes: {' '.join(required_scopes)}",
                        "required_scopes": required_scopes
                    },
                    headers=create_www_authenticate_header("insufficient_scope", required_scopes)
                )
            
            return token_data
        
        return _check_scopes
    
    def create_www_authenticate_header(error: Optional[str] = None, 
                                     required_scopes: Optional[List[str]] = None) -> Dict[str, str]:
        """
        Create WWW-Authenticate header per RFC 6750.
        
        Args:
            error: OAuth error code
            required_scopes: Required scopes for insufficient_scope error
            
        Returns:
            dict: Headers dictionary
        """
        header_parts = ['Bearer realm="flight-api"']
        
        if error:
            header_parts.append(f'error="{error}"')
        
        if required_scopes:
            scope_str = ' '.join(required_scopes)
            header_parts.append(f'scope="{scope_str}"')
        else:
            # Default scopes
            header_parts.append('scope="flight:read flight:book flight:cancel"')
        
        header_parts.append('error_uri="http://localhost:8000/docs"')
        
        return {"WWW-Authenticate": ", ".join(header_parts)}
    
    # Public endpoints
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "MCP Flight Booking Gateway",
            "version": "1.0.0",
            "oauth_enabled": True,
            "auth_server_metadata_url": "http://localhost:8000/.well-known/oauth-authorization-server",
            "timestamp": datetime.now(UTC).isoformat()
        }
    
    @app.get("/.well-known/oauth-protected-resource")
    async def oauth_protected_resource_metadata():
        """OAuth Protected Resource Metadata (RFC 9728)."""
        return {
            "resource": "http://localhost:8001",
            "authorization_servers": ["http://localhost:8000"],
            "scopes_supported": [
                "flight:read",
                "flight:book", 
                "flight:cancel",
                "admin:clients"
            ],
            "bearer_methods_supported": ["header", "body"],
            "resource_documentation": "http://localhost:8001/docs",
            "revocation_endpoint": "http://localhost:8002/oauth/revoke",
            "introspection_endpoint": "http://localhost:8002/oauth/introspect"
        }
    
    @app.get("/mcp/stream")
    async def mcp_stream():
        """MCP streaming HTTP transport endpoint."""
        async def event_stream():
            yield "data: {\"type\": \"init\", \"message\": \"MCP stream initialized\"}\n\n"
            # Additional streaming logic would go here
        
        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive"
            }
        )
    
    # Protected flight booking endpoints
    
    @app.get("/api/flights/search")
    async def search_flights(
        origin: str,
        destination: str,
        departure_date: str,
        return_date: Optional[str] = None,
        passengers: int = 1,
        class_preference: str = "economy",
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
    ):
        """Search for flights with OAuth protection."""
        logger.info(f"gateway : Flight search request: {origin} -> {destination} on {departure_date}")
        
        try:
            # Create search request object
            search_request = FlightSearchRequest(
                origin=origin,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                passengers=passengers,
                class_preference=class_preference
            )
            
            # Search flights
            flights = flight_api.search_flights(search_request)
            
            return {
                "flights": flights,
                "search_criteria": {
                    "origin": origin,
                    "destination": destination,
                    "departure_date": departure_date,
                    "return_date": return_date,
                    "passengers": passengers,
                    "class_preference": class_preference
                },
                "total_results": len(flights),
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Flight search failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "search_failed", "message": str(e)}
            )
    
    @app.post("/api/flights/book")
    async def book_flight(
        booking_request: Dict[str, Any],
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:book"]))
    ):
        """Book a flight with OAuth protection."""
        logger.info(f"Flight booking request: {booking_request}")
        
        try:
            # Book flight
            booking = flight_api.book_flight(booking_request)
            
            return booking
            
        except ValueError as e:
            logger.warning(f"Flight booking validation error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "booking_failed", "message": str(e)}
            )
        except Exception as e:
            logger.error(f"Flight booking failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "booking_failed", "message": str(e)}
            )
    
    @app.get("/api/flights/bookings/{booking_id}")
    async def get_booking(
        booking_id: str,
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
    ):
        """Get booking details with OAuth protection."""
        logger.info(f"Booking details request: {booking_id}")
        
        try:
            booking = flight_api.get_booking(booking_id)
            return booking
            
        except ValueError as e:
            logger.warning(f"Booking not found: {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "booking_not_found", "message": str(e)}
            )
        except Exception as e:
            logger.error(f"Get booking failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "get_booking_failed", "message": str(e)}
            )
    
    @app.delete("/api/flights/bookings/{booking_id}")
    async def cancel_booking(
        booking_id: str,
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:cancel"]))
    ):
        """Cancel a booking with OAuth protection."""
        logger.info(f"Booking cancellation request: {booking_id}")
        
        try:
            result = flight_api.cancel_booking(booking_id)
            return result
            
        except ValueError as e:
            logger.warning(f"Booking cancellation failed: {booking_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "booking_not_found", "message": str(e)}
            )
        except Exception as e:
            logger.error(f"Booking cancellation failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "cancellation_failed", "message": str(e)}
            )
    
    # User-friendly alias endpoints (without /api prefix)
    
    @app.get("/flights/search")
    async def flights_search_alias(
        origin: str,
        destination: str,
        departure_date: str,
        return_date: Optional[str] = None,
        passengers: int = 1,
        class_preference: str = "economy",
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
    ):
        """Search for flights - user-friendly alias endpoint."""
        logger.info(f"gateway : Flight search request: {origin} to {destination} on {departure_date}")
        return await search_flights(origin, destination, departure_date, return_date, passengers, class_preference, token_data)
    
    @app.post("/flights/book")  
    async def flights_book_alias(
        flight_id: str,
        passenger_name: str,
        passenger_email: str,
        seat_preference: Optional[str] = None,
        special_requests: Optional[str] = None,
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:book"]))
    ):
        """Book a flight - user-friendly alias endpoint."""
        logger.info(f"gateway: Book a flight - user-friendly alias endpoint.")
        return await book_flight(flight_id, passenger_name, passenger_email, seat_preference, special_requests, token_data)
    
    @app.get("/bookings")
    async def bookings_list_alias(
        token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
    ):
        """List user bookings - user-friendly alias endpoint."""
        # For simplicity, return all bookings. In a real system, filter by user ID from token
        try:
            # Note: This is a simplified implementation
            # In a real system, you'd get bookings for the specific user from the token
            return {"bookings": [], "message": "Endpoint available - implement user-specific booking retrieval"}
        except Exception as e:
            logger.error(f"List bookings failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "list_bookings_failed", "message": str(e)}
            )
    
    # Add security headers middleware
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
    
    return app


if __name__ == "__main__":
    import uvicorn
    
    app = create_mcp_gateway_app()
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
