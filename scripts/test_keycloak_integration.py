#!/usr/bin/env python3
"""
Test Keycloak integration.

This script tests the connection to your Keycloak instance and verifies
that the dynamic client registration is working.
"""

import asyncio
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.shared.config import get_settings, get_provider_config
from src.auth_server.keycloak import KeycloakIdentityProvider
from src.auth_server.models.client import ClientRegistrationRequest


async def test_keycloak_integration():
    """Test Keycloak integration step by step."""
    
    print("🔑 Testing Keycloak Integration")
    print("=" * 50)
    
    # Get configuration
    settings = get_settings()
    provider_config = get_provider_config(settings)
    
    print(f"Provider Type: {settings.provider_type}")
    print(f"Keycloak URL: {provider_config.get('base_url')}")
    print(f"Keycloak Realm: {provider_config.get('realm')}")
    print()
    
    # Create Keycloak provider
    keycloak = KeycloakIdentityProvider("keycloak-test", provider_config)
    
    # Test 1: Health check
    print("1. Testing Keycloak connectivity...")
    try:
        is_healthy = await keycloak.health_check()
        if is_healthy:
            print("   ✅ Keycloak is accessible and DCR endpoint is available")
        else:
            print("   ❌ Keycloak health check failed")
            return False
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
        return False
    
    print()
    
    # Test 2: Dynamic Client Registration (if no initial access token is set, this might fail)
    print("2. Testing Dynamic Client Registration...")
    try:
        # Create a test client registration request
        registration_request = ClientRegistrationRequest(
            client_name="DCR Test Client",
            redirect_uris=["http://localhost:3000/callback"],
            grant_types=["authorization_code"],
            response_types=["code"],
            application_type="web",
            token_endpoint_auth_method="client_secret_basic"
        )
        
        # Try to register the client
        response = await keycloak.register_client(registration_request)
        
        print(f"   ✅ Client registered successfully!")
        print(f"   Client ID: {response.client_id}")
        print(f"   Client Secret: {response.client_secret[:10]}..." if response.client_secret else "   Client Secret: None")
        print(f"   Registration Access Token: {response.registration_access_token[:20]}..." if response.registration_access_token else "   Registration Access Token: None")
        
        # Test 3: Retrieve the client
        if response.registration_access_token:
            print()
            print("3. Testing client retrieval...")
            try:
                retrieved_client = await keycloak.get_client(
                    response.client_id, 
                    response.registration_access_token
                )
                print(f"   ✅ Client retrieved successfully!")
                print(f"   Retrieved Client Name: {retrieved_client.client_name}")
            except Exception as e:
                print(f"   ❌ Client retrieval failed: {e}")
        
        # Test 4: Delete the client (cleanup)
        if response.registration_access_token:
            print()
            print("4. Cleaning up test client...")
            try:
                deleted = await keycloak.delete_client(
                    response.client_id,
                    response.registration_access_token
                )
                if deleted:
                    print("   ✅ Test client deleted successfully")
                else:
                    print("   ⚠️  Client deletion returned false")
            except Exception as e:
                print(f"   ❌ Client deletion failed: {e}")
        
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"   ❌ Client registration failed: {e}")
        print()
        
        if "Host not trusted" in error_msg or "insufficient_scope" in error_msg:
            print("🔧 Keycloak Configuration Needed:")
            print("   Your Keycloak instance needs to be configured for Dynamic Client Registration.")
            print()
            print("   Step 1: Configure Client Registration Policies")
            print("   1. Go to Keycloak Admin Console (http://localhost:8080)")
            print("   2. Select your realm 'MyRealm'")
            print("   3. Go to 'Client Registration' → 'Client Policies'")
            print("   4. Edit or disable the 'Trusted Hosts' policy to allow your host")
            print("   5. Or add 'localhost' and '127.0.0.1' to trusted hosts")
            print()
            print("   Step 2: Create Initial Access Token (Optional but recommended)")
            print("   1. Go to 'Client Registration' → 'Initial Access Token'")
            print("   2. Click 'Create'")
            print("   3. Set count and expiration as needed")
            print("   4. Copy the generated token")
            print("   5. Add it to your .env file as DCR_KEYCLOAK_INITIAL_ACCESS_TOKEN")
            print()
            print("   Step 3: Alternative - Anonymous Client Registration")
            print("   1. Go to 'Client Registration' → 'Client Policies'")
            print("   2. Edit 'Anonymous Access Policy' to allow registration")
            print("   3. This allows registration without initial access token")
        else:
            print("💡 This might be expected if you haven't configured an initial access token.")
            print("   To enable DCR, you can:")
            print("   1. In Keycloak Admin Console, go to your realm settings")
            print("   2. Go to Client Registration > Initial Access Token")
            print("   3. Create an initial access token")
            print("   4. Add it to your .env file as DCR_KEYCLOAK_INITIAL_ACCESS_TOKEN")
        return False


async def main():
    """Main test function."""
    success = await test_keycloak_integration()
    
    print()
    print("=" * 50)
    if success:
        print("🎉 Keycloak integration test completed successfully!")
        print("   Your Keycloak instance is ready for dynamic client registration.")
    else:
        print("⚠️  Keycloak integration test completed with issues.")
        print("   Check the messages above for configuration steps.")


if __name__ == "__main__":
    asyncio.run(main())
