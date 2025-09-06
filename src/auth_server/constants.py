"""
Constants for Auth Server (Identity Providers)
=============================================
"""

# Server Configuration
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8002
DEFAULT_BASE_URL = f"http://localhost:{DEFAULT_PORT}"

# OAuth/OIDC Endpoints
HEALTH_ENDPOINT = "/health"
OAUTH_AUTHORIZE_ENDPOINT = "/oauth/authorize"
OAUTH_TOKEN_ENDPOINT = "/oauth/token"
JWKS_ENDPOINT = "/.well-known/jwks.json"
OPENID_CONFIG_ENDPOINT = "/.well-known/openid_configuration"

# Keycloak Specific
KEYCLOAK_DEFAULT_BASE_URL = "http://localhost:8080"
KEYCLOAK_DEFAULT_REALM = "master"
KEYCLOAK_ADMIN_PATH = "/admin/realms"
KEYCLOAK_CLIENTS_PATH = "/clients"
KEYCLOAK_PROTOCOL_PATH = "/protocol/openid-connect"
KEYCLOAK_REGISTRATION_PATH = "/clients-registrations/openid-connect"
KEYCLOAK_WELL_KNOWN_PATH = "/.well-known/openid_configuration"

# Okta Specific
OKTA_BASE_URL_TEMPLATE = "https://{domain}.okta.com"
OKTA_OAUTH_PATH = "/oauth2/default/v1"
OKTA_CLIENTS_API_PATH = "/api/v1/apps"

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

# OAuth Grant Types
GRANT_TYPE_CLIENT_CREDENTIALS = "client_credentials"
GRANT_TYPE_AUTHORIZATION_CODE = "authorization_code"
GRANT_TYPE_REFRESH_TOKEN = "refresh_token"

# OAuth Response Types
RESPONSE_TYPE_CODE = "code"
RESPONSE_TYPE_TOKEN = "token"

# OAuth Client Types
CLIENT_TYPE_PUBLIC = "public"
CLIENT_TYPE_CONFIDENTIAL = "confidential"

# OAuth Scopes
SCOPE_OPENID = "openid"
SCOPE_PROFILE = "profile"
SCOPE_EMAIL = "email"
SCOPE_OFFLINE_ACCESS = "offline_access"

# Token Configuration
TOKEN_EXPIRY_ACCESS = 3600  # 1 hour
TOKEN_EXPIRY_REFRESH = 86400  # 24 hours
TOKEN_EXPIRY_ID = 3600  # 1 hour

# Error Codes
ERROR_INVALID_REQUEST = "invalid_request"
ERROR_INVALID_CLIENT = "invalid_client"
ERROR_INVALID_GRANT = "invalid_grant"
ERROR_UNAUTHORIZED_CLIENT = "unauthorized_client"
ERROR_UNSUPPORTED_GRANT_TYPE = "unsupported_grant_type"
ERROR_INVALID_SCOPE = "invalid_scope"
ERROR_ACCESS_DENIED = "access_denied"
ERROR_SERVER_ERROR = "server_error"

# Client Registration
CLIENT_ID_LENGTH = 32
CLIENT_SECRET_LENGTH = 64
DEFAULT_CLIENT_NAME = "DCR Generated Client"

# Timeouts and Retries
HTTP_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
RETRY_BACKOFF = 1  # seconds
