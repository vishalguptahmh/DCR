"""
Unified MCP Server - The One Server to Rule Them All

This module combines:
- OAuth 2.1 token validation 
- Client registration (from api_server)
- Flight booking APIs (from mcp_server/gateway)
- MCP tools and resources for Claude
- HTTP endpoints for dynamic clients

Architecture:
- Claude Desktop ←→ MCP tools (stdio)
- Dynamic Clients ←→ HTTP endpoints  
- Same business logic, different interfaces
"""

import uuid
import logging
import json
from datetime import datetime, UTC
from typing import Dict, List, Optional, Any
from urllib.parse import quote

from fastapi import FastAPI, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

# MCP imports (optional - only if fastmcp is available)
try:
    from fastmcp import FastMCP
    HAS_FASTMCP = True
except ImportError:
    HAS_FASTMCP = False
    FastMCP = None

# Business logic imports (now local)
from .flight_api import FlightBookingAPI, FlightSearchRequest, BookingRequest
from .airports_loader import load_airports_data, format_airports_for_mcp, get_airport_codes
from .constants import CURRENT_PROVIDER, PROVIDER_AUTH_SERVER_URLS
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
)
from src.shared.registration import ClientRegistrationService
from src.shared.dependencies import get_registration_service

logger = logging.getLogger(__name__)


class UnifiedMCPServer:
    """
    The Unified MCP Server - handles everything!
    
    Responsibilities:
    1. OAuth token validation
    2. Client registration (DCR)
    3. Flight booking business logic
    4. MCP tools for Claude
    5. HTTP APIs for dynamic clients
    """
    
    def __init__(self):
        """Initialize the unified server."""
        self.flight_api = FlightBookingAPI()
        self.registration_service = None  # Will be injected
        
        # Initialize MCP server if fastmcp is available
        if HAS_FASTMCP:
            self.mcp_server = FastMCP("VG Flight Booking MCP")
        else:
            self.mcp_server = None
            logger.warning("FastMCP not available - MCP stdio functionality disabled")
        
        # OAuth configuration
        self.jwt_secret = "your-jwt-secret-key"
        self.jwt_algorithm = "HS256"
        self.audience = "flight-api"
        self.introspection_endpoint = "http://localhost:8002/oauth/introspect"
        
        logger.info("🚀 Unified MCP Server initialized")
    
    def create_unified_app(self) -> FastAPI:
        """
        Create the unified FastAPI application with both HTTP and MCP capabilities.
        
        Returns:
            FastAPI: The unified application
        """
        app = FastAPI(
            title="Unified MCP Flight Booking Server",
            description="OAuth 2.1 protected server with client registration, flight booking, and MCP protocol support",
            version="1.0.0",
            docs_url="/docs",
            redoc_url="/redoc"
        )
        
        # Add CORS middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:3000", "http://localhost:5000", "http://localhost:5001"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Security
        security = HTTPBearer(auto_error=False)
        
        # ============================================================================
        # OAUTH TOKEN VALIDATION
        # ============================================================================
        
        def validate_oauth_token(token: str) -> Dict[str, Any]:
            """Validate OAuth access token (JWT or opaque)."""
            try:
                # Try JWT first
                from jose import jwt
                payload = jwt.decode(
                    token, 
                    self.jwt_secret, 
                    algorithms=[self.jwt_algorithm],
                    audience=self.audience
                )
                logger.info(f"✅ JWT token validated for subject: {payload.get('sub')}")
                return payload
            except Exception as jwt_error:
                logger.debug(f"JWT validation failed: {jwt_error}")
                
                # Try opaque token introspection
                try:
                    import httpx
                    response = httpx.post(
                        self.introspection_endpoint,
                        data={"token": token},
                        timeout=10.0
                    )
                    
                    if response.status_code == 200:
                        token_info = response.json()
                        if token_info.get("active", False):
                            logger.info(f"✅ Opaque token validated for subject: {token_info.get('sub')}")
                            return token_info
                    
                    raise Exception("Token introspection failed or token inactive")
                except Exception as introspect_error:
                    logger.warning(f"Token introspection failed: {introspect_error}")
                    raise Exception(f"Token validation failed: {jwt_error}")
        
        def get_current_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
            """Extract and validate token from Authorization header."""
            if not credentials:
                # Include resource_metadata_url in WWW-Authenticate header for MCP discovery
                resource_metadata_url = f"http://localhost:8001/.well-known/oauth-protected-resource"
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={"error": "missing_token", "error_description": "Authorization header required"},
                    headers={"WWW-Authenticate": f"Bearer resource_metadata_url=\"{resource_metadata_url}\""}
                )
            
            try:
                token_data = validate_oauth_token(credentials.credentials)
                return token_data
            except Exception as e:
                logger.warning(f"🚫 Token validation failed: {e}")
                # Include resource_metadata_url in WWW-Authenticate header for MCP discovery
                resource_metadata_url = f"http://localhost:8001/.well-known/oauth-protected-resource"
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={"error": "invalid_token", "error_description": str(e)},
                    headers={"WWW-Authenticate": f"Bearer resource_metadata_url=\"{resource_metadata_url}\""}
                )
        
        def require_scopes(required_scopes: List[str]):
            """Dependency to require specific OAuth scopes."""
            def check_scopes(token_data: Dict[str, Any] = Depends(get_current_token)) -> Dict[str, Any]:
                token_scopes = token_data.get("scope", "").split()
                
                for required_scope in required_scopes:
                    if required_scope not in token_scopes:
                        logger.warning(f"🚫 Insufficient scope. Required: {required_scopes}, Token has: {token_scopes}")
                        # Include resource_metadata_url for MCP discovery
                        resource_metadata_url = f"http://localhost:8001/.well-known/oauth-protected-resource"
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail={
                                "error": "insufficient_scope",
                                "error_description": f"Required scopes: {required_scopes}",
                                "required_scopes": required_scopes
                            },
                            headers={"WWW-Authenticate": f"Bearer scope=\"{' '.join(required_scopes)}\" resource_metadata_url=\"{resource_metadata_url}\""}
                        )
                
                return token_data
            
            return check_scopes
        
        # ============================================================================
        # PUBLIC ENDPOINTS
        # ============================================================================
        
        @app.get("/health")
        async def health_check():
            """Health check endpoint."""
            return {
                "status": "healthy",
                "service": "Unified MCP Flight Booking Server",
                "version": "1.0.0",
                "oauth_enabled": True,
                "mcp_enabled": True,
                "capabilities": ["client_registration", "flight_booking", "mcp_tools", "mcp_resources"],
                "timestamp": datetime.now(UTC).isoformat()
            }
        
        @app.get("/.well-known/oauth-protected-resource")
        async def oauth_protected_resource_metadata():
            """OAuth Protected Resource Metadata (RFC 9728)."""
            return {
                "resource": "http://localhost:8001",
                "authorization_servers": [PROVIDER_AUTH_SERVER_URLS.get(CURRENT_PROVIDER, "http://localhost:8002")],
                "scopes_supported": [
                    "flight:read",
                    "flight:book", 
                    "flight:cancel",
                    "admin:clients"
                ],
                "bearer_methods_supported": ["header"],
                "resource_documentation": "http://localhost:8001/docs",
                "revocation_endpoint": "http://localhost:8002/oauth/revoke",
                "introspection_endpoint": "http://localhost:8002/oauth/introspect"
            }
        
        @app.get("/.well-known/mcp-resource")
        async def mcp_resource_metadata():
            """MCP Resource Metadata Endpoint."""
            return {
                "resource": "mcp://flight-booking-api",
                "authorization_server": PROVIDER_AUTH_SERVER_URLS.get(CURRENT_PROVIDER, "http://localhost:8002"),
                "scopes_supported": [
                    "flight:read",
                    "flight:book", 
                    "flight:cancel"
                ],
                "capabilities": [
                    "client_registration", 
                    "token_exchange",
                    "scope_enforcement",
                    "mcp_tools",
                    "mcp_resources"
                ],
                "resource_documentation": "http://localhost:8001/docs",
                "discovery_endpoint": "http://localhost:8002/.well-known/oauth-authorization-server",
                "mcp_capabilities": "/mcp/capabilities"
            }
        
        # ============================================================================
        # CLIENT REGISTRATION ENDPOINTS (from api_server)
        # ============================================================================
        
        def extract_bearer_token(authorization: Optional[str] = None) -> Optional[str]:
            """Extract bearer token from Authorization header."""
            if not authorization or not authorization.startswith("Bearer "):
                return None
            return authorization[7:]
        
        @app.post("/register", response_model=ClientRegistrationResponse, status_code=status.HTTP_201_CREATED, tags=["Client Registration"])
        async def register_client(
            request: ClientRegistrationRequest,
            service: ClientRegistrationService = Depends(get_registration_service),
            request_obj: Request = None
        ):
            """Register a new OAuth 2.1/OIDC client (RFC 7591)."""
            logger.info(f"=== CLIENT REGISTRATION REQUEST START ===")
            logger.info(f"Registering new client: {request.client_name}")
            
            # Extract initial access token from Authorization header
            authorization = request_obj.headers.get("authorization") if request_obj else None
            initial_access_token = extract_bearer_token(authorization)
            if initial_access_token:
                request.initial_access_token = initial_access_token
                logger.debug(f"Added initial access token to request")
            
            try:
                response = await service.register_client(request)
                logger.info(f"✅ Client registered successfully: {response.client_id}")
                return response
            except Exception as e:
                logger.error(f"❌ Client registration failed: {e}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "registration_failed", "error_description": str(e)}
                )
        
        @app.get("/clients", tags=["Client Management"])
        async def list_clients(
            token_data: Dict[str, Any] = Depends(require_scopes(["admin:clients"]))
        ):
            """List all registered clients (admin only)."""
            # Implementation here - get from registration service
            return {"message": "List clients endpoint", "client_count": 0}
        
        @app.get("/clients/{client_id}", tags=["Client Management"])
        async def get_client(
            client_id: str,
            token_data: Dict[str, Any] = Depends(require_scopes(["admin:clients"]))
        ):
            """Get client details by ID."""
            return {"client_id": client_id, "message": "Client details"}
        
        # ============================================================================
        # FLIGHT BOOKING ENDPOINTS (from mcp_server/gateway)
        # ============================================================================
        
        @app.get("/api/flights/search", tags=["Flight Booking"])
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
            logger.info(f"Flight search: {origin} -> {destination} on {departure_date}")
            
            try:
                search_request = FlightSearchRequest(
                    origin=origin,
                    destination=destination,
                    departure_date=departure_date,
                    return_date=return_date,
                    passengers=passengers,
                    class_preference=class_preference
                )
                
                flights = self.flight_api.search_flights(search_request)
                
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
        
        @app.post("/api/flights/book", tags=["Flight Booking"])
        async def book_flight(
            booking_request: Dict[str, Any],
            token_data: Dict[str, Any] = Depends(require_scopes(["flight:book"]))
        ):
            """Book a flight with OAuth protection."""
            logger.info(f"Flight booking request: {booking_request}")
            
            try:
                booking_req = BookingRequest(
                    flight_id=booking_request["flight_id"],
                    passenger_name=booking_request["passenger_name"],
                    passenger_email=booking_request["passenger_email"],
                    seat_preference=booking_request.get("seat_preference"),
                    special_requests=booking_request.get("special_requests")
                )
                
                booking = self.flight_api.book_flight(booking_req)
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
        
        # ============================================================================
        # AIRPORTS DATA ENDPOINTS
        # ============================================================================
        
        @app.get("/api/airports", tags=["Airport Data"])
        async def get_airports_list(
            token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
        ):
            """Get list of available airports with OAuth protection."""
            try:
                airports_data = load_airports_data()
                return {
                    "airports": airports_data["airports"],
                    "metadata": airports_data.get("metadata", {}),
                    "codes": list(airports_data["airports"].keys()),
                    "count": len(airports_data["airports"]),
                    "timestamp": datetime.now(UTC).isoformat()
                }
            except Exception as e:
                logger.error(f"Failed to load airports data: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail={"error": "airports_load_failed", "message": str(e)}
                )
        
        @app.get("/api/airports/{airport_code}", tags=["Airport Data"])
        async def get_airport_details(
            airport_code: str,
            token_data: Dict[str, Any] = Depends(require_scopes(["flight:read"]))
        ):
            """Get details for a specific airport."""
            try:
                airports_data = load_airports_data()
                airport = airports_data["airports"].get(airport_code.upper())
                
                if not airport:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail={"error": "airport_not_found", "airport_code": airport_code}
                    )
                
                return {
                    "airport": airport,
                    "timestamp": datetime.now(UTC).isoformat()
                }
                
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Failed to get airport {airport_code}: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail={"error": "airport_fetch_failed", "message": str(e)}
                )
        
        # ============================================================================
        # MCP CAPABILITIES FOR DYNAMIC CLIENTS
        # ============================================================================
        
        @app.get("/mcp/capabilities", tags=["MCP Integration"])
        async def get_mcp_capabilities(
            token_data: Dict[str, Any] = Depends(get_current_token)
        ):
            """Get available MCP tools and resources for dynamic clients."""
            return {
                "server": "Unified MCP Flight Booking Server",
                "version": "1.0.0",
                "tools": [
                    {
                        "name": "search_flights",
                        "description": "Search for flights between airports",
                        "parameters": {
                            "origin": {"type": "string", "description": "Origin airport code"},
                            "destination": {"type": "string", "description": "Destination airport code"},
                            "departure_date": {"type": "string", "description": "Departure date (YYYY-MM-DD)"},
                            "access_token": {"type": "string", "description": "OAuth access token"}
                        }
                    },
                    {
                        "name": "book_flight",
                        "description": "Book a flight",
                        "parameters": {
                            "flight_id": {"type": "string", "description": "Flight ID to book"},
                            "passenger_name": {"type": "string", "description": "Passenger name"},
                            "passenger_email": {"type": "string", "description": "Passenger email"},
                            "access_token": {"type": "string", "description": "OAuth access token"}
                        }
                    },
                    {
                        "name": "register_client",
                        "description": "Register a new OAuth client",
                        "parameters": {
                            "client_name": {"type": "string", "description": "Client application name"},
                            "redirect_uris": {"type": "array", "description": "Redirect URIs"},
                            "access_token": {"type": "string", "description": "OAuth access token"}
                        }
                    },
                    {
                        "name": "get_airports",
                        "description": "Get available airports list",
                        "parameters": {
                            "access_token": {"type": "string", "description": "OAuth access token"}
                        }
                    }
                ],
                "resources": [
                    {
                        "name": "airports",
                        "description": "Available airports database",
                        "uri": "file://airports"
                    }
                ],
                "invoke_endpoint": "/mcp/invoke/{tool_name}"
            }
        
        @app.post("/mcp/invoke/{tool_name}", tags=["MCP Integration"])
        async def invoke_mcp_tool(
            tool_name: str,
            parameters: Dict[str, Any]
        ):
            """Invoke MCP tools via HTTP for dynamic clients."""
            # Extract and validate token from parameters
            access_token = parameters.pop("access_token", None)
            if not access_token:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={"error": "missing_token", "error_description": "access_token parameter required"}
                )
            
            # Validate token
            try:
                token_data = validate_oauth_token(access_token)
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={"error": "invalid_token", "error_description": str(e)}
                )
            
            # Route to appropriate tool
            if tool_name == "search_flights":
                return await self._invoke_search_flights_tool(parameters, token_data)
            elif tool_name == "book_flight":
                return await self._invoke_book_flight_tool(parameters, token_data)
            elif tool_name == "register_client":
                return await self._invoke_register_client_tool(parameters, token_data)
            elif tool_name == "get_airports":
                return await self._invoke_get_airports_tool(parameters, token_data)
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"error": "tool_not_found", "error_description": f"Tool '{tool_name}' not found"}
                )
        
        return app
    
    # ============================================================================
    # MCP TOOL IMPLEMENTATIONS
    # ============================================================================
    
    async def _invoke_search_flights_tool(self, parameters: Dict[str, Any], token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Implementation for search_flights MCP tool."""
        # Check scopes
        token_scopes = token_data.get("scope", "").split()
        if "flight:read" not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "insufficient_scope", "required_scopes": ["flight:read"]}
            )
        
        # Execute flight search
        try:
            search_request = FlightSearchRequest(
                origin=parameters["origin"],
                destination=parameters["destination"],
                departure_date=parameters["departure_date"],
                return_date=parameters.get("return_date"),
                passengers=parameters.get("passengers", 1),
                class_preference=parameters.get("class_preference", "economy")
            )
            
            flights = self.flight_api.search_flights(search_request)
            return {
                "tool": "search_flights",
                "result": flights,
                "count": len(flights)
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "tool_execution_failed", "message": str(e)}
            )
    
    async def _invoke_book_flight_tool(self, parameters: Dict[str, Any], token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Implementation for book_flight MCP tool."""
        # Check scopes
        token_scopes = token_data.get("scope", "").split()
        if "flight:book" not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "insufficient_scope", "required_scopes": ["flight:book"]}
            )
        
        # Execute flight booking
        try:
            booking_req = BookingRequest(
                flight_id=parameters["flight_id"],
                passenger_name=parameters["passenger_name"],
                passenger_email=parameters["passenger_email"],
                seat_preference=parameters.get("seat_preference"),
                special_requests=parameters.get("special_requests")
            )
            
            booking = self.flight_api.book_flight(booking_req)
            return {
                "tool": "book_flight",
                "result": booking
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "tool_execution_failed", "message": str(e)}
            )
    
    async def _invoke_register_client_tool(self, parameters: Dict[str, Any], token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Implementation for register_client MCP tool."""
        # Check scopes
        token_scopes = token_data.get("scope", "").split()
        if "admin:clients" not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "insufficient_scope", "required_scopes": ["admin:clients"]}
            )
        
        # Execute client registration
        try:
            from src.shared.dependencies import get_registration_service
            service = get_registration_service()
            
            request = ClientRegistrationRequest(
                client_name=parameters["client_name"],
                redirect_uris=parameters.get("redirect_uris", []),
                grant_types=parameters.get("grant_types", ["authorization_code"]),
                response_types=parameters.get("response_types", ["code"])
            )
            
            response = await service.register_client(request)
            return {
                "tool": "register_client",
                "result": response.model_dump()
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "tool_execution_failed", "message": str(e)}
            )
    
    async def _invoke_get_airports_tool(self, parameters: Dict[str, Any], token_data: Dict[str, Any]) -> Dict[str, Any]:
        """Implementation for get_airports MCP tool."""
        # Check scopes
        token_scopes = token_data.get("scope", "").split()
        if "flight:read" not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "insufficient_scope", "required_scopes": ["flight:read"]}
            )
        
        # Load airports data
        try:
            airports_data = load_airports_data()
            return {
                "tool": "get_airports",
                "result": {
                    "airports": airports_data["airports"],
                    "metadata": airports_data.get("metadata", {}),
                    "codes": list(airports_data["airports"].keys()),
                    "count": len(airports_data["airports"])
                }
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": "tool_execution_failed", "message": str(e)}
            )


def create_unified_mcp_server() -> FastAPI:
    """
    Factory function to create the unified MCP server.
    
    Returns:
        FastAPI: The unified server application
    """
    server = UnifiedMCPServer()
    return server.create_unified_app()


# For MCP tools (Claude Desktop integration)
def setup_mcp_tools():
    """Setup MCP tools for Claude Desktop (stdio transport)."""
    if not HAS_FASTMCP:
        logger.error("FastMCP not available - cannot setup MCP tools")
        return None
    
    mcp = FastMCP("VG Flight Booking MCP")
    
    @mcp.tool()
    def search_flights(origin: str, destination: str, departure_date: str, access_token: str) -> str:
        """
        Search for flights between airports.
        
        Args:
            origin: Origin airport code (e.g., 'DEL', 'BOM')
            destination: Destination airport code  
            departure_date: Departure date (YYYY-MM-DD)
            access_token: OAuth access token
            
        Returns:
            str: JSON string with flight search results
        """
        try:
            # Create server instance and validate token
            server = UnifiedMCPServer()
            token_data = server.validate_oauth_token(access_token)
            
            # Check scope
            token_scopes = token_data.get("scope", "").split()
            if "flight:read" not in token_scopes:
                return json.dumps({"error": "insufficient_scope", "required": ["flight:read"]})
            
            # Execute search
            search_request = FlightSearchRequest(
                origin=origin,
                destination=destination,
                departure_date=departure_date
            )
            
            flights = server.flight_api.search_flights(search_request)
            return json.dumps({
                "flights": flights,
                "count": len(flights),
                "search_criteria": {
                    "origin": origin,
                    "destination": destination,
                    "departure_date": departure_date
                }
            })
            
        except Exception as e:
            return json.dumps({"error": "search_failed", "message": str(e)})
    
    @mcp.tool()
    def book_flight(flight_id: str, passenger_name: str, passenger_email: str, access_token: str) -> str:
        """
        Book a flight.
        
        Args:
            flight_id: Flight ID to book
            passenger_name: Passenger name
            passenger_email: Passenger email
            access_token: OAuth access token
            
        Returns:
            str: JSON string with booking confirmation
        """
        try:
            # Create server instance and validate token
            server = UnifiedMCPServer()
            token_data = server.validate_oauth_token(access_token)
            
            # Check scope
            token_scopes = token_data.get("scope", "").split()
            if "flight:book" not in token_scopes:
                return json.dumps({"error": "insufficient_scope", "required": ["flight:book"]})
            
            # Execute booking
            booking_req = BookingRequest(
                flight_id=flight_id,
                passenger_name=passenger_name,
                passenger_email=passenger_email
            )
            
            booking = server.flight_api.book_flight(booking_req)
            return json.dumps({"booking": booking})
            
        except Exception as e:
            return json.dumps({"error": "booking_failed", "message": str(e)})
    
    @mcp.tool()
    def get_airports(access_token: str) -> str:
        """
        Get available airports list.
        
        Args:
            access_token: OAuth access token
            
        Returns:
            str: JSON string with airports data
        """
        try:
            # Create server instance and validate token
            server = UnifiedMCPServer()
            token_data = server.validate_oauth_token(access_token)
            
            # Check scope
            token_scopes = token_data.get("scope", "").split()
            if "flight:read" not in token_scopes:
                return json.dumps({"error": "insufficient_scope", "required": ["flight:read"]})
            
            # Load airports data
            airports_data = load_airports_data()
            return json.dumps({
                "airports": airports_data["airports"],
                "metadata": airports_data.get("metadata", {}),
                "codes": list(airports_data["airports"].keys()),
                "count": len(airports_data["airports"])
            })
            
        except Exception as e:
            return json.dumps({"error": "airports_load_failed", "message": str(e)})
    
    @mcp.resource("file://airports")
    def get_airports_resource() -> str:
        """Get available airports database."""
        try:
            # Load real airports data from airports.json
            airports_data = load_airports_data()
            formatted_output = format_airports_for_mcp(airports_data)
            return formatted_output
            
        except Exception as e:
            return f"Error loading airports: {str(e)}"
    
    return mcp


if __name__ == "__main__":
    import uvicorn
    
    app = create_unified_mcp_server()
    print("🚀 Starting Unified MCP Server on http://localhost:8001")
    print("📚 API Documentation: http://localhost:8001/docs")
    print("🔧 MCP Capabilities: http://localhost:8001/mcp/capabilities")
    uvicorn.run(app, host="0.0.0.0", port=8001)
