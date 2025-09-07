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
            "registration_endpoint": "http://localhost:8000/register",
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
