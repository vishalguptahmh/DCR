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
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Server settings
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    
    # Provider settings
    provider_type: str = Field(default="mock", description="Identity provider type (mock, keycloak, okta)")
    provider_url: Optional[str] = Field(default=None, description="Identity provider base URL")
    provider_realm: Optional[str] = Field(default=None, description="Provider realm/domain")
    
    # Security settings
    cors_origins: list[str] = Field(default=["*"], description="CORS allowed origins")
    require_https: bool = Field(default=False, description="Require HTTPS for all requests")
    
    # Provider-specific settings
    keycloak_admin_username: Optional[str] = Field(default=None, description="Keycloak admin username")
    keycloak_admin_password: Optional[str] = Field(default=None, description="Keycloak admin password")
    keycloak_admin_client_id: str = Field(default="admin-cli", description="Keycloak admin client ID")
    
    okta_api_token: Optional[str] = Field(default=None, description="Okta API token")
    okta_org_url: Optional[str] = Field(default=None, description="Okta organization URL")
    
    # Database settings (for future use)
    database_url: Optional[str] = Field(default=None, description="Database URL")
    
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
    
    base_config = {
        "type": provider_type,
        "url": settings.provider_url,
        "realm": settings.provider_realm,
    }
    
    if provider_type == "keycloak":
        base_config.update({
            "admin_username": settings.keycloak_admin_username,
            "admin_password": settings.keycloak_admin_password,
            "admin_client_id": settings.keycloak_admin_client_id,
        })
    elif provider_type == "okta":
        base_config.update({
            "api_token": settings.okta_api_token,
            "org_url": settings.okta_org_url,
        })
    
    return base_config
