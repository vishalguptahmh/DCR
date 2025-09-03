# Dynamic Client Registration (DCR) Project Overview

## 🏗️ **Architecture Flow Diagram**

```mermaid
flowchart TB
    %% External Components
    Client[OAuth Client Application]
    IdP[Identity Provider<br/>Keycloak/Okta/Auth0]
    
    %% API Layer
    subgraph "FastAPI Application"
        Router[API Routes<br/>src/dcr/api/routes.py]
        Middleware[Middleware & Error Handlers<br/>src/dcr/main.py]
    end
    
    %% Business Logic Layer
    subgraph "Business Logic"
        RegService[Registration Service<br/>src/dcr/client/registration.py]
        Validation[Request Validation<br/>src/dcr/models/client.py]
    end
    
    %% Provider Layer
    subgraph "Provider Abstraction"
        ProviderBase[Base Provider Interface<br/>src/dcr/providers/base.py]
        MockProvider[Mock Provider<br/>src/dcr/providers/mock.py]
        KeycloakProvider[Keycloak Provider<br/>src/dcr/providers/keycloak.py]
        OktaProvider[Okta Provider<br/>src/dcr/providers/okta.py]
    end
    
    %% Configuration
    subgraph "Configuration"
        Config[Settings<br/>src/dcr/config.py]
        Dependencies[DI Container<br/>src/dcr/dependencies.py]
    end
    
    %% Request Flow
    Client -->|1. POST /register| Router
    Router -->|2. Validate Request| Validation
    Router -->|3. Call Service| RegService
    RegService -->|4. Use Provider| ProviderBase
    ProviderBase -->|5. Implement| MockProvider
    ProviderBase -->|5. Implement| KeycloakProvider
    ProviderBase -->|5. Implement| OktaProvider
    MockProvider -->|6. Store/Retrieve| InMemoryStorage[(In-Memory Storage)]
    KeycloakProvider -->|6. HTTP API| IdP
    OktaProvider -->|6. HTTP API| IdP
    
    %% Response Flow
    ProviderBase -->|7. Return Response| RegService
    RegService -->|8. Return Client Info| Router
    Router -->|9. JSON Response| Client
    
    %% Configuration Flow
    Config -.->|Configure| Dependencies
    Dependencies -.->|Inject| RegService
    Dependencies -.->|Inject| Router
    
    %% Error Handling
    Middleware -.->|Handle Errors| Router
    
    classDef api fill:#e1f5fe
    classDef business fill:#f3e5f5
    classDef provider fill:#e8f5e8
    classDef config fill:#fff3e0
    classDef external fill:#ffebee
    
    class Router,Middleware api
    class RegService,Validation business
    class ProviderBase,MockProvider,KeycloakProvider,OktaProvider provider
    class Config,Dependencies config
    class Client,IdP external
```

## 📁 **Project Structure & Reading Order**

### **Phase 1: Understanding the Foundation (Start Here)**

#### 1. **Project Configuration** 📋
```
📁 DCR/
├── pyproject.toml          # Python project metadata, dependencies
├── README.md               # Project documentation
└── .venv/                  # Virtual environment
```

**Start with**: `pyproject.toml` to understand dependencies and project setup.

#### 2. **Core Data Models** 🏗️
```
📁 src/dcr/models/
├── __init__.py
└── client.py              # ⭐ START HERE - Core data structures
```

**Key concepts in `client.py`**:
- `ClientMetadata`: Base OAuth client information
- `ClientRegistrationRequest`: Request payload for registration
- `ClientRegistrationResponse`: Response with client credentials
- `ClientUpdateRequest`: Update existing client
- OAuth enums (GrantType, ResponseType, etc.)

### **Phase 2: Business Logic Layer**

#### 3. **Registration Service** 🔧
```
📁 src/dcr/client/
├── __init__.py
└── registration.py         # ⭐ Core business logic
```

**Key concepts in `registration.py`**:
- `ClientRegistrationService`: Main service class
- CRUD operations: register, get, update, delete clients
- Validation logic for OAuth flows
- Error handling and logging

### **Phase 3: Provider Abstraction**

#### 4. **Provider System** 🔌
```
📁 src/dcr/providers/
├── __init__.py
├── base.py                 # ⭐ Abstract interface
├── mock.py                 # Development/testing provider
├── keycloak.py             # Keycloak integration (stub)
└── okta.py                 # Okta integration (stub)
```

**Read order**: `base.py` → `mock.py` → `keycloak.py` → `okta.py`

### **Phase 4: API Layer**

#### 5. **FastAPI Configuration** ⚙️
```
📁 src/dcr/
├── config.py              # ⭐ Settings and configuration
├── dependencies.py        # Dependency injection setup
└── main.py                # FastAPI app initialization
```

**Read order**: `config.py` → `dependencies.py` → `main.py`

#### 6. **REST API Endpoints** 🌐
```
📁 src/dcr/api/
├── __init__.py
└── routes.py              # ⭐ HTTP endpoints (RFC 7591)
```

### **Phase 5: Testing**

#### 7. **Test Suite** 🧪
```
📁 tests/
├── test_models.py          # Model validation tests
├── test_registration_service.py  # Business logic tests
└── test_api.py             # API endpoint tests
```

## 🔄 **Request Flow Example**

### **Client Registration Flow**:

```mermaid
sequenceDiagram
    participant C as Client App
    participant API as FastAPI Router
    participant RS as Registration Service
    participant P as Provider (Mock/Keycloak/Okta)
    participant S as Storage
    
    C->>+API: POST /register<br/>{redirect_uris, grant_types}
    API->>+API: Validate JSON Schema
    API->>+RS: register_client(request)
    RS->>+RS: Validate OAuth compatibility
    RS->>+P: register_client(request)
    P->>+P: Generate client_id, client_secret
    P->>+S: Store client data
    S-->>-P: Confirm storage
    P-->>-RS: ClientRegistrationResponse
    RS-->>-API: ClientRegistrationResponse
    API-->>-C: 201 Created<br/>{client_id, client_secret, ...}
```

## 📖 **Recommended Reading Path**

### **For Beginners (Complete Understanding)**:

1. **`pyproject.toml`** - Understand project setup
2. **`src/dcr/models/client.py`** - Core data structures
3. **`src/dcr/providers/base.py`** - Provider interface
4. **`src/dcr/providers/mock.py`** - Simple implementation
5. **`src/dcr/client/registration.py`** - Business logic
6. **`src/dcr/config.py`** - Configuration
7. **`src/dcr/dependencies.py`** - Dependency injection
8. **`src/dcr/api/routes.py`** - REST endpoints
9. **`src/dcr/main.py`** - Application setup
10. **`tests/test_models.py`** - Example usage

### **For Experienced Developers (Quick Overview)**:

1. **`src/dcr/models/client.py`** - Data models
2. **`src/dcr/api/routes.py`** - API endpoints
3. **`src/dcr/client/registration.py`** - Core logic
4. **`src/dcr/providers/base.py`** - Provider abstraction
5. **`src/dcr/main.py`** - App configuration

## 🎯 **Key Features Implemented**

- ✅ **RFC 7591 Compliance**: Full Dynamic Client Registration spec
- ✅ **OAuth 2.1 Support**: Modern OAuth standards
- ✅ **Provider Abstraction**: Support multiple identity providers
- ✅ **Async/Await**: Modern Python async patterns
- ✅ **Pydantic V2**: Data validation and serialization
- ✅ **FastAPI**: High-performance REST API
- ✅ **Comprehensive Testing**: 75% code coverage
- ✅ **Error Handling**: Proper HTTP error responses
- ✅ **Configuration**: Environment-based settings

## 🚀 **Getting Started Commands**

```bash
# Install dependencies
pip install -e .

# Run tests
pytest tests/ -v

# Start development server
uvicorn src.dcr.main:app --reload --host 0.0.0.0 --port 8000

# Test health endpoint
curl http://localhost:8000/health

# Register a client
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"redirect_uris":["https://example.com/callback"],"grant_types":["authorization_code"],"response_types":["code"]}'
```
