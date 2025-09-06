#!/usr/bin/env python3
"""
Show all computed Keycloak URLs for verification.

This utility displays all the automatically computed URLs from your
base Keycloak configuration, making it easy to verify your setup.
"""

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.shared.config import get_settings


def show_keycloak_config():
    """Display all Keycloak configuration and computed URLs."""
    
    print("🔑 Keycloak Configuration Summary")
    print("=" * 60)
    
    settings = get_settings()
    
    # Show basic configuration
    print("📋 Basic Configuration:")
    print(f"   Provider Type: {settings.provider_type}")
    print(f"   Keycloak Base URL: {settings.keycloak_base_url}")
    print(f"   Realm: {settings.keycloak_realm}")
    print(f"   Initial Access Token: {'✅ Set' if settings.keycloak_initial_access_token else '❌ Not Set'}")
    print()
    
    # Show all computed URLs
    print("🔗 Automatically Computed URLs:")
    print(f"   Realm URL:")
    print(f"     {settings.keycloak_realm_url}")
    print()
    print(f"   DCR Registration Endpoint:")
    print(f"     {settings.keycloak_registration_endpoint}")
    print()
    print(f"   OpenID Connect Endpoints:")
    print(f"     Token: {settings.keycloak_token_endpoint}")
    print(f"     UserInfo: {settings.keycloak_userinfo_endpoint}")
    print(f"     JWKS: {settings.keycloak_jwks_uri}")
    print(f"     Introspection: {settings.keycloak_introspection_endpoint}")
    print(f"     Well-Known Config: {settings.keycloak_well_known_endpoint}")
    print()
    print(f"   Admin API Base:")
    print(f"     {settings.keycloak_admin_base_url}")
    print()
    
    # Show verification steps
    print("✅ Verification Steps:")
    print("   1. Check Keycloak is running:")
    print(f"      curl {settings.keycloak_base_url}")
    print()
    print("   2. Check realm configuration:")
    print(f"      curl {settings.keycloak_well_known_endpoint}")
    print()
    print("   3. Test DCR endpoint (may require access token):")
    print(f"      curl {settings.keycloak_registration_endpoint}")
    print()
    
    # Configuration guidance
    print("🔧 Configuration Tips:")
    print("   To change Keycloak setup, only modify these in .env:")
    print("     DCR_KEYCLOAK_BASE_URL=http://your-keycloak:8080")
    print("     DCR_KEYCLOAK_REALM=YourRealm")
    print("   All other URLs are automatically computed!")
    print()
    print("   For DCR testing, also set:")
    print("     DCR_KEYCLOAK_INITIAL_ACCESS_TOKEN=your_token")


if __name__ == "__main__":
    show_keycloak_config()
