"""
Configuration management for the DCR application.

This module handles configuration loading from environment variables
and provides settings for different environments.
"""

from typing import Dict, Any, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden using environment variables with
    the DCR_ prefix (e.g., DCR_DEBUG=true).
    """
    
    # Application settings
    app_name: str = Field(default="Dynamic Client Registration", description="Application name")
    debug: bool = Field(default=True, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Server settings
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    
    # Provider settings - SIMPLIFIED: Only configure base URL and realm
    provider_type: str = Field(default="mock", description="Identity provider type (mock, keycloak, okta)")
    
    # Keycloak settings - ONLY THESE TWO FIELDS NEEDED!
    keycloak_base_url: str = Field(default="http://localhost:8080", description="Keycloak base URL (e.g., http://localhost:8080)")
    keycloak_realm: str = Field(default="MyRealm", description="Keycloak realm name")
    
    # Optional Keycloak settings
    keycloak_initial_access_token: Optional[str] = Field(default=None, description="Keycloak initial access token for DCR")
    keycloak_admin_username: Optional[str] = Field(default=None, description="Keycloak admin username")
    keycloak_admin_password: Optional[str] = Field(default=None, description="Keycloak admin password")
    keycloak_admin_client_id: str = Field(default="admin-cli", description="Keycloak admin client ID")
    
    # Okta settings
    okta_api_token: Optional[str] = Field(default=None, description="Okta API token")
    okta_org_url: Optional[str] = Field(default=None, description="Okta organization URL")
    
    # Legacy fields for backward compatibility (deprecated)
    provider_url: Optional[str] = Field(default=None, description="[DEPRECATED] Use keycloak_base_url instead")
    provider_realm: Optional[str] = Field(default=None, description="[DEPRECATED] Use keycloak_realm instead")
    
    # Security settings
    cors_origins: list[str] = Field(default=["*"], description="CORS allowed origins")
    require_https: bool = Field(default=False, description="Require HTTPS for all requests")
    
    # Database settings (for future use)
    database_url: Optional[str] = Field(default=None, description="Database URL")
    
    # Computed properties for Keycloak URLs
    @property
    def keycloak_realm_url(self) -> str:
        """Get the Keycloak realm URL."""
        base_url = self.keycloak_base_url.rstrip('/')
        return f"{base_url}/realms/{self.keycloak_realm}"
    
    @property
    def keycloak_registration_endpoint(self) -> str:
        """Get the Keycloak DCR registration endpoint."""
        return f"{self.keycloak_realm_url}/clients-registrations/openid-connect"
    
    @property
    def keycloak_token_endpoint(self) -> str:
        """Get the Keycloak token endpoint."""
        return f"{self.keycloak_realm_url}/protocol/openid-connect/token"
    
    @property
    def keycloak_userinfo_endpoint(self) -> str:
        """Get the Keycloak userinfo endpoint."""
        return f"{self.keycloak_realm_url}/protocol/openid-connect/userinfo"
    
    @property
    def keycloak_jwks_uri(self) -> str:
        """Get the Keycloak JWKS URI."""
        return f"{self.keycloak_realm_url}/protocol/openid-connect/certs"
    
    @property
    def keycloak_introspection_endpoint(self) -> str:
        """Get the Keycloak token introspection endpoint."""
        return f"{self.keycloak_realm_url}/protocol/openid-connect/token/introspect"
    
    @property
    def keycloak_well_known_endpoint(self) -> str:
        """Get the Keycloak OpenID Connect configuration endpoint."""
        return f"{self.keycloak_realm_url}/.well-known/openid-configuration"
    
    @property 
    def keycloak_admin_base_url(self) -> str:
        """Get the Keycloak admin API base URL."""
        base_url = self.keycloak_base_url.rstrip('/')
        return f"{base_url}/admin/realms/{self.keycloak_realm}"
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "DCR_"
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings (cached).
    
    Returns:
        Settings: Application settings instance
    """
    return Settings()


def get_provider_config(settings: Settings) -> Dict[str, Any]:
    """
    Get provider-specific configuration.
    
    Args:
        settings: Application settings
        
    Returns:
        dict: Provider configuration
    """
    provider_type = settings.provider_type.lower()
    
    if provider_type == "keycloak":
        return {
            "type": provider_type,
            "base_url": settings.keycloak_base_url,
            "realm": settings.keycloak_realm,
            "initial_access_token": settings.keycloak_initial_access_token,
            "admin_username": settings.keycloak_admin_username,
            "admin_password": settings.keycloak_admin_password,
            "admin_client_id": settings.keycloak_admin_client_id,
        }
    elif provider_type == "okta":
        return {
            "type": provider_type,
            "api_token": settings.okta_api_token,
            "org_url": settings.okta_org_url,
        }
    else:  # mock provider
        return {
            "type": "mock",
            "url": settings.provider_url or "http://localhost:8000",
            "realm": settings.provider_realm or "test",
        }
