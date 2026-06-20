#!/usr/bin/env python3
"""
Authorization Server entry point - OAuth provider mock server
"""

import os
import sys
import uvicorn
import logging

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi import FastAPI
from src.auth_server.mock import MockIdentityProvider
from src.auth_server.constants import (
    DEFAULT_HOST, DEFAULT_PORT, DEFAULT_BASE_URL,
    HEALTH_ENDPOINT, OAUTH_AUTHORIZE_ENDPOINT, OAUTH_TOKEN_ENDPOINT,
    TOKEN_EXPIRY_ACCESS, HTTP_200_OK
)
from src.shared.config import get_settings, get_provider_config,Settings
from src.auth_server.models.client import ClientRegistrationRequest
def create_auth_server():
    """Create mock authorization server for testing."""
    app = FastAPI(title="Mock Authorization Server", version="1.0.0")
    
    @app.get("/health")
    async def health():
        return {"status": "healthy", "service": "mock-auth-server"}
    
    @app.get("/.well-known/oauth-authorization-server")
    async def oauth_discovery():
        """OAuth 2.0 Authorization Server Metadata (RFC 8414)."""
        return {
            "issuer": "http://localhost:8002",
            "authorization_endpoint": "http://localhost:8002/oauth/authorize",
            "token_endpoint": "http://localhost:8002/oauth/token",
            "introspection_endpoint": "http://localhost:8002/oauth/introspect",
            "registration_endpoint": "http://localhost:8002/register",
            "scopes_supported": ["flight:read", "flight:book", "flight:cancel"],
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "client_credentials"],
            "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post"],
            "introspection_endpoint_auth_methods_supported": ["client_secret_basic"],
            "code_challenge_methods_supported": ["S256"],
            "service_documentation": "http://localhost:8002/docs"
        }

    @app.get("/oauth/authorize")
    async def authorize():
        # Simple mock authorization endpoint
        return {
            "message": "Authorization endpoint - implement full OAuth flow as needed",
            "status": "mock_implementation"
        }
    
    @app.post("/oauth/token")  
    async def get_token():
        return {
            "access_token": "mock-access-token",
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "flight:read flight:book"
        }
    
    @app.get("/register")  
    async def registerClient(request: ClientRegistrationRequest):
        # provider_config =   get_provider_config(get_settings())
        # ip =  MockIdentityProvider("mock-provider", provider_config)
        # ip.register_client(request)
        # return {
        #     "access_token": "mock-access-token",
        #     "token_type": "Bearer",
        #     "expires_in": 3600,
        #     "scope": "flight:read flight:book"
        # }
        return {
                "redirect_uris": [
                    "http://localhost:5001/callback"
                ],
                "token_endpoint_auth_method": "client_secret_basic",
                "grant_types": [
                    "implicit",
                    "client_credentials"
                ],
                "response_types": [
                    "id_token",
                    "id_token token"
                ],
                "client_id": "d9fcf362-3325-4237-a061-24cf204b3289",
                "client_secret": "X93NVmx9JSiIyEg2SGnb8K1r5WyZ2Se9",
                "client_name": "MCP Client",
                "scope": "flight:read flight:book",
                "subject_type": "public",
                "request_uris": [],
                "tls_client_certificate_bound_access_tokens": false,
                "dpop_bound_access_tokens": false,
                "post_logout_redirect_uris": [
                    "http://localhost:5001/callback"
                ],
                "client_id_issued_at": 1757524486,
                "client_secret_expires_at": 0,
                "registration_client_uri": "http://127.0.0.1:8080/realms/MyRealm/clients-registrations/openid-connect/d9fcf362-3325-4237-a061-24cf204b3289",
                "registration_access_token": "eyJhbGciOiJIUzUxMiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJlZjM1NzRmYS04MmI0LTQ5N2UtOGEyZC1iYTI0ZDcxMjc4OTcifQ.eyJleHAiOjAsImlhdCI6MTc1NzUyNDQ4NiwianRpIjoiNGI4N2JiNmMtYTVmMC03NGRkLTM4MzUtYWJiNGY2YTcwMzQyIiwiaXNzIjoiaHR0cDovLzEyNy4wLjAuMTo4MDgwL3JlYWxtcy9NeVJlYWxtIiwiYXVkIjoiaHR0cDovLzEyNy4wLjAuMTo4MDgwL3JlYWxtcy9NeVJlYWxtIiwidHlwIjoiUmVnaXN0cmF0aW9uQWNjZXNzVG9rZW4iLCJyZWdpc3RyYXRpb25fYXV0aCI6ImFub255bW91cyJ9.JoP6mRwyhNxFnTzV_6n-CNtjx8rDBWIr1t_YD8eRKno_LQEjMv0CkDoilFSdPk4wgARMZ-FTiVhKxlWs2iSTbA",
                "backchannel_logout_session_required": false,
                "require_pushed_authorization_requests": false,
                "frontchannel_logout_session_required": false
                }
    
    @app.post("/oauth/introspect")
    async def introspect_token():
        return {
            "active": True,
            "sub": "mock-client",
            "aud": "flight-api", 
            "scope": "flight:read flight:book",
            "exp": 9999999999
        }
    
    return app

if __name__ == '__main__':
    logger = logging.getLogger(__name__)
    app = create_auth_server()
    logger.info(f"🔐 Starting Mock Authorization Server on {DEFAULT_BASE_URL}")
    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)
