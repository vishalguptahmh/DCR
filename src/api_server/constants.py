"""
Constants for API Server (DCR)
============================
"""

# Server Configuration
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000
DEFAULT_BASE_URL = f"http://localhost:{DEFAULT_PORT}"

# API Endpoints
API_PREFIX = "/api/v1"
HEALTH_ENDPOINT = "/health"
DOCS_ENDPOINT = "/docs"
REDOC_ENDPOINT = "/redoc"

# HTTP Headers
CONTENT_TYPE_JSON = "application/json"
ACCEPT_JSON = "application/json"
AUTHORIZATION_HEADER = "Authorization"
BEARER_PREFIX = "Bearer "

# HTTP Status Codes
HTTP_200_OK = 200
HTTP_201_CREATED = 201
HTTP_400_BAD_REQUEST = 400
HTTP_401_UNAUTHORIZED = 401
HTTP_403_FORBIDDEN = 403
HTTP_404_NOT_FOUND = 404
HTTP_409_CONFLICT = 409
HTTP_500_INTERNAL_SERVER_ERROR = 500

# DCR Specific Constants
DCR_CLIENT_ID_PREFIX = "dcr_client_"
DCR_CLIENT_SECRET_LENGTH = 32
DCR_ACCESS_TOKEN_EXPIRY = 3600  # 1 hour in seconds
DCR_REFRESH_TOKEN_EXPIRY = 86400  # 24 hours in seconds

# Error Messages
ERROR_INVALID_REQUEST = "invalid_request"
ERROR_INVALID_CLIENT = "invalid_client"
ERROR_UNAUTHORIZED_CLIENT = "unauthorized_client"
ERROR_UNSUPPORTED_GRANT_TYPE = "unsupported_grant_type"
ERROR_INVALID_SCOPE = "invalid_scope"

# CORS Configuration
CORS_ORIGINS = ["*"]
CORS_METHODS = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
CORS_HEADERS = ["*"]

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"
