"""
Constants for MCP Server (Flight Booking API Gateway)
===================================================
"""

CURRENT_PROVIDER = "keycloak"

PROVIDER_AUTH_SERVER_URLS = {
    "mock": "http://localhost:8000",
    "keycloak": "http://localhost:8080/realms/MyRealm",
    "okta": "http://localhost:8081"
}

# Server Configuration
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8001
DEFAULT_BASE_URL = f"http://localhost:{DEFAULT_PORT}"

# API Endpoints
API_PREFIX = "/api/v1"
HEALTH_ENDPOINT = "/health"
DOCS_ENDPOINT = "/docs"
REDOC_ENDPOINT = "/redoc"

# Flight API Endpoints
FLIGHTS_ENDPOINT = "/flights"
BOOKINGS_ENDPOINT = "/bookings"
AIRPORTS_ENDPOINT = "/airports"
SEARCH_ENDPOINT = "/search"

# Authentication Endpoints
TOKEN_INFO_ENDPOINT = "/token/info"
JWKS_ENDPOINT = "/.well-known/jwks.json"

# HTTP Headers
CONTENT_TYPE_JSON = "application/json"
ACCEPT_JSON = "application/json"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "
WWW_AUTHENTICATE_HEADER = "WWW-Authenticate"

# HTTP Status Codes
HTTP_200_OK = 200
HTTP_201_CREATED = 201
HTTP_400_BAD_REQUEST = 400
HTTP_401_UNAUTHORIZED = 401
HTTP_403_FORBIDDEN = 403
HTTP_404_NOT_FOUND = 404
HTTP_409_CONFLICT = 409
HTTP_500_INTERNAL_SERVER_ERROR = 500

# OAuth/JWT Configuration
JWT_ALGORITHM = "RS256"
JWT_AUDIENCE = "flight-booking-api"
JWT_ISSUER = "flight-booking-system"
JWT_EXPIRY = 3600  # 1 hour

# Flight Booking Constants
MIN_FLIGHT_PRICE = 3000  # ₹3000
MAX_FLIGHT_PRICE = 5000  # ₹5000
DEFAULT_FLIGHT_DURATION = 120  # 2 hours in minutes
DEFAULT_AVAILABLE_SEATS = 200

# Flight Status
FLIGHT_STATUS_SCHEDULED = "scheduled"
FLIGHT_STATUS_BOARDING = "boarding"
FLIGHT_STATUS_DEPARTED = "departed"
FLIGHT_STATUS_ARRIVED = "arrived"
FLIGHT_STATUS_CANCELLED = "cancelled"
FLIGHT_STATUS_DELAYED = "delayed"

# Booking Status
BOOKING_STATUS_CONFIRMED = "confirmed"
BOOKING_STATUS_PENDING = "pending"
BOOKING_STATUS_CANCELLED = "cancelled"

# Airlines
AIRLINES = {
    "AI": "Air India",
    "6E": "IndiGo", 
    "SG": "SpiceJet",
    "UK": "Vistara",
    "G8": "GoAir",
    "PA": "Pune Airways",
    "SC": "Sky Connect"
}

# Airport Codes (Common Indian Airports)
AIRPORT_CODES = {
    "DEL": "Delhi",
    "BOM": "Mumbai", 
    "BLR": "Bangalore",
    "MAA": "Chennai",
    "CCU": "Kolkata",
    "PNQ": "Pune",
    "HYD": "Hyderabad",
    "AMD": "Ahmedabad",
    "COK": "Kochi",
    "GOI": "Goa"
}

# Error Messages
ERROR_INVALID_TOKEN = "invalid_token"
ERROR_INSUFFICIENT_SCOPE = "insufficient_scope" 
ERROR_TOKEN_EXPIRED = "token_expired"
ERROR_FLIGHT_NOT_FOUND = "flight_not_found"
ERROR_BOOKING_NOT_FOUND = "booking_not_found"
ERROR_INVALID_FLIGHT_DATA = "invalid_flight_data"
ERROR_SEATS_UNAVAILABLE = "seats_unavailable"

# CORS Configuration
CORS_ORIGINS = ["*"]
CORS_METHODS = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_HEADERS = ["*"]

# Rate Limiting
RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_WINDOW = 60  # seconds

# Timeouts
HTTP_TIMEOUT = 30  # seconds
DATABASE_TIMEOUT = 10  # seconds

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"

# File Paths
AIRPORTS_JSON_FILE = "airports.json"

# MCP Protocol Constants
MCP_VERSION = "2024-11-05"
MCP_PROTOCOL_VERSION = "1.0.0"

# Resource Server Info
RESOURCE_SERVER_NAME = "VG Flight Booking API"
RESOURCE_SERVER_VERSION = "1.0.0"
RESOURCE_DOCUMENTATION_URL = f"{DEFAULT_BASE_URL}{DOCS_ENDPOINT}"

# Default Authorization Server (for testing)
DEFAULT_AUTH_SERVER = "http://localhost:8000"
DEFAULT_AUTH_SERVER_DOCS = f"{DEFAULT_AUTH_SERVER}/docs"
