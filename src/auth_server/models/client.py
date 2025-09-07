"""
Core models for Dynamic Client Registration.

This module defines all the Pydantic models used for client registration,
following RFC 7591 specifications and OAuth 2.1/OpenID Connect standards.
"""

from enum import Enum
from typing import List, Optional, Union
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator, HttpUrl, ConfigDict, AnyUrl


class GrantType(str, Enum):
    """OAuth 2.1 grant types."""
    AUTHORIZATION_CODE = "authorization_code"
    IMPLICIT = "implicit"
    PASSWORD = "password"
    CLIENT_CREDENTIALS = "client_credentials"
    REFRESH_TOKEN = "refresh_token"
    JWT_BEARER = "urn:ietf:params:oauth:grant-type:jwt-bearer"
    SAML2_BEARER = "urn:ietf:params:oauth:grant-type:saml2-bearer"


class ResponseType(str, Enum):
    """OAuth 2.1 response types."""
    CODE = "code"
    TOKEN = "token"
    ID_TOKEN = "id_token"
    NONE = "none"  # Added for Keycloak compatibility
    CODE_TOKEN = "code token"
    CODE_ID_TOKEN = "code id_token"
    TOKEN_ID_TOKEN = "token id_token"
    CODE_TOKEN_ID_TOKEN = "code token id_token"


class ApplicationType(str, Enum):
    """OAuth 2.1 application types."""
    WEB = "web"
    NATIVE = "native"


class TokenEndpointAuthMethod(str, Enum):
    """Token endpoint authentication methods."""
    CLIENT_SECRET_POST = "client_secret_post"
    CLIENT_SECRET_BASIC = "client_secret_basic"
    CLIENT_SECRET_JWT = "client_secret_jwt"
    PRIVATE_KEY_JWT = "private_key_jwt"
    TLS_CLIENT_AUTH = "tls_client_auth"
    NONE = "none"

class PKCE_CODE_CHALLENGE(str, Enum):
    """
    PKCE code challenge methods.
    https://tools.ietf.org/html/rfc7636#section-4.2
    """
    S256 = "S256"
    PLAIN = "plain"

#   https://tools.ietf.org/html/rfc7636#section-4.2
PKCE_CODE_CHALLENGE_MIN_LENGTH = 43
PKCE_CODE_CHALLENGE_MAX_LENGTH = 128

# https://tools.ietf.org/html/rfc7636#section-4.1
PKCE_CODE_VERIFIER_MIN_LENGTH = 43
PKCE_CODE_VERIFIER_MAX_LENGTH = 128

class ClientMetadata(BaseModel):
    """
    Base client metadata model following RFC 7591.
    
    This model contains all the metadata fields that can be specified
    for an OAuth 2.1/OpenID Connect client.
    """
    
    # Core required fields
    redirect_uris: Optional[List[AnyUrl]] = Field(
        default=None, 
        description="Array of redirection URI strings for use in redirect-based flows",
        min_length=1
    )
    
    # Core optional fields with defaults
    grant_types: Optional[List[GrantType]] = Field(
        default=[GrantType.AUTHORIZATION_CODE],
        description="Array of OAuth 2.1 grant type strings"
    )
    
    response_types: Optional[List[ResponseType]] = Field(
        default=[ResponseType.CODE],
        description="Array of OAuth 2.1 response type strings"
    )
    
    application_type: Optional[ApplicationType] = Field(
        default=ApplicationType.WEB,
        description="Kind of the application (web or native)"
    )
    
    token_endpoint_auth_method: Optional[TokenEndpointAuthMethod] = Field(
        default=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        description="Authentication method for the token endpoint"
    )
    
    # Client information fields
    client_name: Optional[str] = Field(
        default=None,
        description="Human-readable string name of the client"
    )
    
    client_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string of a web page providing information about the client"
    )
    
    logo_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that references a logo for the client"
    )
    
    scope: Optional[str] = Field(
        default=None,
        description="String containing a space-separated list of scope values"
    )
    
    contacts: Optional[List[str]] = Field(
        default=None,
        description="Array of strings representing ways to contact people responsible for this client"
    )
    
    # Legal and policy URIs
    tos_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable terms of service document"
    )
    
    policy_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable privacy policy document"
    )
    
    # JWKS information
    jwks_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string referencing the client's JSON Web Key Set document"
    )
    
    jwks: Optional[dict] = Field(
        default=None,
        description="Client's JSON Web Key Set document value"
    )
    
    # Software information
    software_id: Optional[str] = Field(
        default=None,
        description="UUID string identifier for the software that comprises the client"
    )
    
    software_version: Optional[str] = Field(
        default=None,
        description="Version identifier string for the software that comprises the client"
    )
    
    @field_validator('redirect_uris')
    @classmethod
    def validate_redirect_uris(cls, v, info):
        """Ensure redirect_uris is not empty, except for client_credentials flow."""
        if not v:
            # Allow empty redirect_uris for client_credentials flow
            grant_types = info.data.get('grant_types', [])
            if grant_types and len(grant_types) == 1 and grant_types[0] == GrantType.CLIENT_CREDENTIALS:
                return v  # Allow empty redirect_uris for client_credentials
            raise ValueError("redirect_uris cannot be empty")
        return v
    
    @field_validator('grant_types')
    @classmethod
    def validate_grant_types(cls, v):
        """Ensure grant_types is not empty if provided."""
        if v is not None and not v:
            raise ValueError("grant_types cannot be empty if provided")
        return v
    
    @field_validator('response_types')
    @classmethod
    def validate_response_types(cls, v, info):
        """Ensure response_types is not empty if provided, except for client_credentials."""
        if v is not None and not v:
            # Check if this is for client_credentials only
            grant_types = info.data.get('grant_types', [])
            if grant_types and len(grant_types) == 1 and grant_types[0] == GrantType.CLIENT_CREDENTIALS:
                return v  # Allow empty response_types for client_credentials
            raise ValueError("response_types cannot be empty if provided")
        return v
    
    @model_validator(mode='after')
    def validate_grant_and_response_type_compatibility(self):
        """Ensure grant_types and response_types are compatible."""
        if self.grant_types and self.response_types:
            # For client_credentials grant, response_types should be empty
            if GrantType.CLIENT_CREDENTIALS in self.grant_types:
                # If client_credentials is the only grant type, clear response_types
                if len(self.grant_types) == 1 and self.grant_types[0] == GrantType.CLIENT_CREDENTIALS:
                    self.response_types = []
        return self

    model_config = ConfigDict(
        use_enum_values=True,
        str_strip_whitespace=True,
        arbitrary_types_allowed=True
    )
    
    def model_dump(self, **kwargs):
        """Override model_dump to serialize URLs as strings."""
        data = super().model_dump(**kwargs)
        # Convert HttpUrl objects to strings
        if 'redirect_uris' in data and data['redirect_uris']:
            data['redirect_uris'] = [str(uri) for uri in data['redirect_uris']]
        if 'client_uri' in data and data['client_uri']:
            data['client_uri'] = str(data['client_uri'])
        if 'logo_uri' in data and data['logo_uri']:
            data['logo_uri'] = str(data['logo_uri'])
        if 'tos_uri' in data and data['tos_uri']:
            data['tos_uri'] = str(data['tos_uri'])
        if 'policy_uri' in data and data['policy_uri']:
            data['policy_uri'] = str(data['policy_uri'])
        if 'jwks_uri' in data and data['jwks_uri']:
            data['jwks_uri'] = str(data['jwks_uri'])
        return data


class ClientRegistrationRequest(ClientMetadata):
    """
    Client registration request model.
    
    Extends ClientMetadata with fields specific to the registration request.
    """
    
    initial_access_token: Optional[str] = Field(
        default=None,
        description="Initial access token for client registration"
    )
    
    # Override redirect_uris to make it optional for registration requests
    redirect_uris: Optional[List[AnyUrl]] = Field(
        default=None,
        description="Array of redirection URI strings for use in redirect-based flows"
    )
    
    @field_validator('redirect_uris')
    @classmethod
    def validate_redirect_uris_optional(cls, v, info):
        """Validate redirect_uris based on grant types."""
        # If grant types require redirect URIs, they must be provided
        values = info.data if info.data else {}
        grant_types = values.get('grant_types', [GrantType.AUTHORIZATION_CODE])
        
        requires_redirect = any(
            grant in [GrantType.AUTHORIZATION_CODE, GrantType.IMPLICIT] 
            for grant in grant_types
        )
        
        if requires_redirect and (not v or len(v) == 0):
            raise ValueError("redirect_uris required for authorization_code and implicit grants")
        
        return v


class ClientRegistrationResponse(BaseModel):
    """
    Client registration response model.
    
    Contains all client metadata plus registration-specific fields.
    This model is separate from ClientMetadata to avoid inheritance validation issues.
    """
    
    # Response-specific fields that allow more flexible validation
    redirect_uris: Optional[List[AnyUrl]] = Field(
        default=None,
        description="Array of redirection URI strings for use in redirect-based flows"
    )
    
    # Core optional fields with defaults
    grant_types: Optional[List[GrantType]] = Field(
        default=[GrantType.AUTHORIZATION_CODE],
        description="Array of OAuth 2.1 grant type strings"
    )
    
    response_types: Optional[List[ResponseType]] = Field(
        default=[ResponseType.CODE],
        description="Array of OAuth 2.1 response type strings"
    )
    
    application_type: Optional[ApplicationType] = Field(
        default=ApplicationType.WEB,
        description="Kind of the application (web or native)"
    )
    
    token_endpoint_auth_method: Optional[TokenEndpointAuthMethod] = Field(
        default=TokenEndpointAuthMethod.CLIENT_SECRET_BASIC,
        description="Authentication method for the token endpoint"
    )
    
    # Client information fields
    client_name: Optional[str] = Field(
        default=None,
        description="Human-readable string name of the client"
    )
    
    client_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string of a web page providing information about the client"
    )
    
    logo_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that references a logo for the client"
    )
    
    scope: Optional[str] = Field(
        default=None,
        description="String containing a space-separated list of scope values"
    )
    
    contacts: Optional[List[str]] = Field(
        default=None,
        description="Array of strings representing ways to contact people responsible for this client"
    )
    
    # Legal and policy URIs
    tos_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable terms of service document"
    )
    
    policy_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable privacy policy document"
    )
    
    # JWKS information
    jwks_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string referencing the client's JSON Web Key Set document"
    )
    
    jwks: Optional[dict] = Field(
        default=None,
        description="Client's JSON Web Key Set document value"
    )
    
    # Software information
    software_id: Optional[str] = Field(
        default=None,
        description="UUID string identifier for the software that comprises the client"
    )
    
    software_version: Optional[str] = Field(
        default=None,
        description="Version identifier string for the software that comprises the client"
    )
    
    # Required response fields
    client_id: str = Field(
        ...,
        description="OAuth 2.1 client identifier string"
    )
    
    client_secret: Optional[str] = Field(
        default=None,
        description="OAuth 2.1 client secret string"
    )
    
    registration_access_token: Optional[str] = Field(
        default=None,
        description="Registration access token for client configuration endpoint"
    )
    
    registration_client_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string of the client configuration endpoint"
    )
    
    # Timestamp fields
    client_id_issued_at: Optional[datetime] = Field(
        default=None,
        description="Time at which the client identifier was issued"
    )
    
    client_secret_expires_at: Optional[Union[datetime, int]] = Field(
        default=None,
        description="Time at which the client secret will expire or 0 if it will not expire"
    )
    
    # Additional metadata from provider
    additional_metadata: Optional[dict] = Field(
        default=None,
        description="Additional metadata from the identity provider"
    )
    
    model_config = ConfigDict(
        use_enum_values=True,
        str_strip_whitespace=True
    )
    
    def model_dump(self, **kwargs):
        """Override model_dump to serialize URLs as strings."""
        data = super().model_dump(**kwargs)
        # Convert HttpUrl objects to strings  
        if 'registration_client_uri' in data and data['registration_client_uri']:
            data['registration_client_uri'] = str(data['registration_client_uri'])
        return data


class ClientUpdateRequest(BaseModel):
    """
    Client update request model.
    
    Contains fields that can be updated for an existing client.
    All fields are optional to allow partial updates.
    """
    
    client_name: Optional[str] = Field(
        default=None,
        description="Human-readable string name of the client"
    )
    
    redirect_uris: Optional[List[AnyUrl]] = Field(
        default=None,
        description="Array of redirection URI strings for use in redirect-based flows"
    )
    
    grant_types: Optional[List[GrantType]] = Field(
        default=None,
        description="Array of OAuth 2.1 grant type strings"
    )
    
    response_types: Optional[List[ResponseType]] = Field(
        default=None,
        description="Array of OAuth 2.1 response type strings"
    )
    
    application_type: Optional[ApplicationType] = Field(
        default=None,
        description="Kind of the application (web or native)"
    )
    
    token_endpoint_auth_method: Optional[TokenEndpointAuthMethod] = Field(
        default=None,
        description="Authentication method for the token endpoint"
    )
    
    client_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string of a web page providing information about the client"
    )
    
    logo_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that references a logo for the client"
    )
    
    scope: Optional[str] = Field(
        default=None,
        description="String containing a space-separated list of scope values"
    )
    
    contacts: Optional[List[str]] = Field(
        default=None,
        description="Array of strings representing ways to contact people responsible for this client"
    )
    
    tos_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable terms of service document"
    )
    
    policy_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string that points to a human-readable privacy policy document"
    )
    
    jwks_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URL string referencing the client's JSON Web Key Set document"
    )
    
    jwks: Optional[dict] = Field(
        default=None,
        description="Client's JSON Web Key Set document value"
    )
    
    software_id: Optional[str] = Field(
        default=None,
        description="UUID string identifier for the software that comprises the client"
    )
    
    software_version: Optional[str] = Field(
        default=None,
        description="Version identifier string for the software that comprises the client"
    )

    model_config = ConfigDict(
        use_enum_values=True,
        str_strip_whitespace=True
    )


class ErrorResponse(BaseModel):
    """
    OAuth 2.1 error response model.
    
    Used for returning error information in API responses.
    """
    
    error: str = Field(
        ...,
        description="Single ASCII error code"
    )
    
    error_description: Optional[str] = Field(
        default=None,
        description="Human-readable ASCII text providing additional information"
    )
    
    error_uri: Optional[HttpUrl] = Field(
        default=None,
        description="URI identifying a human-readable web page with information about the error"
    )

    model_config = ConfigDict(
        str_strip_whitespace=True
    )
