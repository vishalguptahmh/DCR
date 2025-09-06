#!/usr/bin/env python3
"""
Authorization Server entry point - OAuth provider mock server
"""

import os
import sys
import uvicorn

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
    app = create_auth_server()
    print(f"🔐 Starting Mock Authorization Server on {DEFAULT_BASE_URL}")
    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)
