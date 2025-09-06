#!/usr/bin/env python3
"""
Start the DCR API server configured for Keycloak.

This script starts the Dynamic Client Registration API server
with Keycloak integration enabled.
"""

import os
import sys
import uvicorn

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Ensure we're using Keycloak provider
os.environ['DCR_PROVIDER_TYPE'] = 'keycloak'
os.environ['DCR_KEYCLOAK_BASE_URL'] = 'http://127.0.0.1:8080'
os.environ['DCR_KEYCLOAK_REALM'] = 'MyRealm'
os.environ['DCR_DEBUG'] = 'true'
os.environ['DCR_LOG_LEVEL'] = 'DEBUG'

from src.api_server.main import app

if __name__ == '__main__':
    print("🔑 Starting DCR API Server with Keycloak Integration")
    print("=" * 50)
    print(f"Provider: Keycloak")
    print(f"Keycloak URL: http://127.0.0.1:8080")
    print(f"Realm: MyRealm")
    print(f"API Server: http://localhost:8000")
    print()
    print("📖 API Documentation available at:")
    print("   • Swagger UI: http://localhost:8000/docs")
    print("   • ReDoc: http://localhost:8000/redoc")
    print()
    print("🔧 Configure Keycloak for DCR:")
    print("   1. Admin Console: http://localhost:8080")
    print("   2. Go to MyRealm → Client Registration")
    print("   3. Configure policies and initial access tokens")
    print()
    print("🚀 Starting server...")
    print()
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_level="info"
    )
