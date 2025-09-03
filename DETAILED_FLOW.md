# Understanding the DCR Request Flow

## 🔄 **Detailed Request Flow Analysis**

### **Example: Client Registration Request**

```mermaid
sequenceDiagram
    participant Client as OAuth Client App
    participant Router as FastAPI Router<br/>(routes.py)
    participant Service as Registration Service<br/>(registration.py)
    participant Provider as Mock Provider<br/>(mock.py)
    participant Storage as In-Memory Storage

    Note over Client,Storage: Client Registration Flow

    Client->>+Router: POST /register
    Note right of Client: {<br/>  "redirect_uris": ["https://app.com/callback"],<br/>  "grant_types": ["authorization_code"],<br/>  "response_types": ["code"]<br/>}

    Router->>+Router: 1. Parse JSON Body
    Note right of Router: Pydantic validates<br/>ClientRegistrationRequest

    Router->>+Service: 2. service.register_client(request)
    
    Service->>+Service: 3. Validate OAuth Rules
    Note right of Service: • Check grant_types vs response_types<br/>• Validate redirect_uris for code flow<br/>• Apply default values

    Service->>+Provider: 4. provider.register_client(request)
    
    Provider->>+Provider: 5. Generate Credentials
    Note right of Provider: • client_id: "client-abc123"<br/>• client_secret: "secret-xyz789"<br/>• registration_access_token: "token-456"

    Provider->>+Storage: 6. Store Client Data
    Storage-->>-Provider: ✅ Stored

    Provider-->>-Service: 7. ClientRegistrationResponse
    Service-->>-Router: 8. Return Response
    Router-->>-Client: 9. HTTP 201 Created
    Note left of Router: {<br/>  "client_id": "client-abc123",<br/>  "client_secret": "secret-xyz789",<br/>  "registration_access_token": "token-456",<br/>  "registration_client_uri": "http://localhost:8000/clients/client-abc123"<br/>}
```

## 📁 **File-by-File Deep Dive**

### **1. Entry Point: `src/dcr/main.py`**
```python
# This is where the FastAPI app is created and configured
app = FastAPI(
    title="Dynamic Client Registration API",
    description="RFC 7591 compliant DCR implementation",
    version="0.1.0"
)

# Middleware for CORS, error handling, logging
app.add_middleware(CORSMiddleware, ...)

# Include our API routes
app.include_router(router, prefix="")
```

### **2. Routes: `src/dcr/api/routes.py`**
```python
@router.post("/register")
async def register_client(
    request: ClientRegistrationRequest,  # Pydantic validates this
    service: ClientRegistrationService = Depends(get_registration_service)
):
    """Handle client registration requests"""
    return await service.register_client(request)
```

### **3. Business Logic: `src/dcr/client/registration.py`**
```python
async def register_client(self, request: ClientRegistrationRequest):
    """
    1. Validate the request (OAuth compatibility)
    2. Call the provider to actually register
    3. Return the response with credentials
    """
    self._validate_registration_request(request)
    return await self.provider.register_client(request)
```

### **4. Provider Implementation: `src/dcr/providers/mock.py`**
```python
async def register_client(self, request: ClientRegistrationRequest):
    """
    1. Generate unique client_id and client_secret
    2. Create registration_access_token for future operations
    3. Store client data in memory
    4. Return ClientRegistrationResponse
    """
    client_id = f"client-{uuid.uuid4().hex[:8]}"
    # ... generate credentials and store
```

## 🧪 **Testing the Flow**

### **Unit Tests Structure:**
```
tests/
├── test_models.py           # Test data validation
├── test_registration_service.py  # Test business logic
└── test_api.py             # Test HTTP endpoints
```

### **Example Test:**
```python
def test_register_client_success():
    """Test successful client registration"""
    request = ClientRegistrationRequest(
        redirect_uris=["https://example.com/callback"],
        grant_types=[GrantType.AUTHORIZATION_CODE],
        response_types=[ResponseType.CODE]
    )
    
    response = await service.register_client(request)
    
    assert response.client_id is not None
    assert response.client_secret is not None
```

## 🔧 **Configuration System**

### **Environment Variables:**
```bash
DCR_PROVIDER_TYPE=mock           # Which provider to use
DCR_PROVIDER_URL=http://...      # Provider URL (for Keycloak/Okta)
DCR_DEBUG=true                   # Enable debug logging
DCR_CORS_ORIGINS=["http://localhost:3000"]  # CORS settings
```

### **Provider Configuration:**
```python
# In dependencies.py
def get_provider_config():
    settings = get_settings()
    
    if settings.provider_type == "mock":
        return MockIdentityProvider("mock", {"url": "http://localhost:8000"})
    elif settings.provider_type == "keycloak":
        return KeycloakIdentityProvider("keycloak", {
            "url": settings.provider_url,
            "realm": settings.provider_realm
        })
```

## 🎯 **Key Design Patterns Used**

1. **Repository Pattern**: Providers abstract the storage/retrieval
2. **Dependency Injection**: Services are injected via FastAPI's `Depends()`
3. **Factory Pattern**: Provider creation based on configuration
4. **Adapter Pattern**: Different providers implement same interface
5. **Command Pattern**: Each API endpoint handles a specific command
6. **Strategy Pattern**: Different providers = different strategies

## 🚀 **How to Extend**

### **Adding a New Provider (e.g., Auth0):**

1. **Create provider class:**
```python
# src/dcr/providers/auth0.py
class Auth0IdentityProvider(IdentityProvider):
    async def register_client(self, request):
        # Implement Auth0 API calls
        pass
```

2. **Update factory:**
```python
# In dependencies.py
elif settings.provider_type == "auth0":
    return Auth0IdentityProvider("auth0", config)
```

3. **Add configuration:**
```python
# In config.py
auth0_domain: Optional[str] = Field(default=None)
auth0_management_token: Optional[str] = Field(default=None)
```

### **Adding New Endpoints:**
```python
# In routes.py
@router.get("/clients/{client_id}/metadata")
async def get_client_metadata(client_id: str):
    """RFC extension: Get client metadata"""
    pass
```
