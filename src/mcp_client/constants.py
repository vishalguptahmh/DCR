"""
Constants for MCP Client (Flask UI)
=================================
"""

# Server Configuration
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5001
DEFAULT_BASE_URL = f"http://localhost:{DEFAULT_PORT}"

# Flask Configuration
SECRET_KEY_LENGTH = 32
DEBUG_MODE = True  # Production setting
TEMPLATE_FOLDER = "templates"
STATIC_FOLDER = "static"

# API Server Configuration
API_SERVER_BASE_URL = "http://localhost:8001"
API_SERVER_DOCS_URL = f"{API_SERVER_BASE_URL}/docs"

# MCP Gateway Configuration  
MCP_GATEWAY_BASE_URL = "http://localhost:8001"
MCP_GATEWAY_DOCS_URL = f"{MCP_GATEWAY_BASE_URL}/docs"

# Auth Server Configuration
AUTH_SERVER_BASE_URL = "http://localhost:8002"

# HTTP Headers
CONTENT_TYPE_JSON = "application/json"
CONTENT_TYPE_HTML = "text/html"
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

# current provider
CURRENT_PROVIDER = "keycloak"

# Provider Configurations
PROVIDERS = {
    "mock": {
        "name": "Mock Provider",
        "authorization_endpoint": f"{AUTH_SERVER_BASE_URL}/oauth/authorize",
        "token_endpoint": f"{AUTH_SERVER_BASE_URL}/oauth/token",
        "registration_endpoint": f"{API_SERVER_BASE_URL}/register",
        "metadata_url": f"{API_SERVER_BASE_URL}/.well-known/openid_configuration"
    },
    "keycloak": {
        "name": "Keycloak",
        "authorization_endpoint": "http://localhost:8080/realms/MyRealm/protocol/openid-connect/auth",
        "token_endpoint": "http://localhost:8080/realms/MyRealm/protocol/openid-connect/token",
        "registration_endpoint": "http://localhost:8001/register",  # Use our DCR API that delegates to Keycloak
        "metadata_url": "http://localhost:8080/realms/MyRealm/.well-known/openid_configuration"
    },
    "okta": {
        "name": "Okta",
        "authorization_endpoint": "https://dev-example.okta.com/oauth2/default/v1/authorize",
        "token_endpoint": "https://dev-example.okta.com/oauth2/default/v1/token",
        "registration_endpoint": "https://dev-example.okta.com/oauth2/v1/clients",
        "metadata_url": "https://dev-example.okta.com/oauth2/default/.well-known/oauth_authorization_server"
    }
}

# OAuth Configuration
OAUTH_SCOPES = ["openid", "profile", "email"]
OAUTH_RESPONSE_TYPE = "code"
OAUTH_GRANT_TYPE = "authorization_code"
OAUTH_CLIENT_TYPES = ["public", "confidential"]

# Client Registration Defaults
DEFAULT_CLIENT_NAME = "MCP Client Application"
DEFAULT_CLIENT_DESCRIPTION = "OAuth 2.1 DCR Test Client"
DEFAULT_REDIRECT_URIS = [
    f"{DEFAULT_BASE_URL}/callback",
    f"{DEFAULT_BASE_URL}/oauth/callback"
]
DEFAULT_POST_LOGOUT_REDIRECT_URIS = [
    f"{DEFAULT_BASE_URL}/",
    f"{DEFAULT_BASE_URL}/logout"
]

# UI Configuration
FLASH_MESSAGE_CATEGORIES = {
    "success": "alert-success",
    "error": "alert-danger", 
    "warning": "alert-warning",
    "info": "alert-info"
}

# Pagination
CLIENTS_PER_PAGE = 10
MAX_CLIENTS_PER_PAGE = 50

# Timeouts
HTTP_TIMEOUT = 30  # seconds
SESSION_TIMEOUT = 3600  # 1 hour

# File Upload Limits
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
ALLOWED_EXTENSIONS = {".json", ".txt", ".pem", ".key"}

# Toast Notification Timeout
TOAST_TIMEOUT = 5000  # 5 seconds in milliseconds

# Form Field Limits
MAX_CLIENT_NAME_LENGTH = 100
MAX_CLIENT_DESCRIPTION_LENGTH = 500
MAX_REDIRECT_URI_LENGTH = 200
MAX_SCOPE_LENGTH = 200

# Error Messages
ERROR_INVALID_PROVIDER = "Invalid provider selected"
ERROR_REGISTRATION_FAILED = "Client registration failed"
ERROR_CLIENT_NOT_FOUND = "Client not found"
ERROR_INVALID_CLIENT_DATA = "Invalid client data"
ERROR_NETWORK_ERROR = "Network error occurred"
ERROR_UNAUTHORIZED = "Unauthorized access"

# Success Messages
SUCCESS_CLIENT_REGISTERED = "Client registered successfully"
SUCCESS_CLIENT_UPDATED = "Client updated successfully"
SUCCESS_CLIENT_DELETED = "Client deleted successfully"

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"

# Development Configuration
FLASK_ENV = "development"
FLASK_DEBUG = True
WERKZEUG_DEBUG_PIN = "off"

# Template Globals
CURRENT_YEAR = 2024
APP_NAME = "OAuth 2.1 DCR Client"
APP_VERSION = "1.0.0"
