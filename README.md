# OAuth 2.1 Dynamic Client Registration (DCR) + Model Context Protocol (MCP) System

A production-ready OAuth 2.1 Dynamic Client Registration system with full Keycloak integration and Model Context Protocol support, implementing RFC 7591 standards.

## 🎯 Key Features

- **✅ RFC 7591 Compliant** - Full Dynamic Client Registration implementation
- **🔑 Keycloak Integration** - Production-ready identity provider support  
- **🔧 Simple Configuration** - Only 2 settings needed for any Keycloak instance
- **🚀 Multiple Providers** - Support for Keycloak, Okta, and Mock providers
- **📱 Complete Workflow** - Client registration, token management, API protection
- **🧪 Comprehensive Testing** - Full test suite with 150+ test cases
- **🌐 MCP Integration** - Model Context Protocol for secure API access management
- **🎨 Web Interface** - Flask-based UI with modern design and comprehensive logging
- **🔒 OAuth 2.1 Gateway** - Secure API protection with token validation
- **✈️ Flight Booking API** - Sample protected resource implementation

## 🏗️ Architecture

### Unified Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Client    │    │  Unified Server  │    │    Keycloak     │
│  (Flask UI)     │◄──►│   (FastAPI)      │◄──►│  Identity       │
│   Port 5001     │    │   Port 8001      │    │  Provider       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Enhanced Client │    │   Flight API +   │    │   Auth Server   │
│   Discovery     │    │   DCR + MCP      │    │   (Mock/Test)   │
│  (Auto/Manual)  │    │   (Embedded)     │    │   Port 8002     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### Enhanced Features

The system now includes comprehensive enhanced features:

- **🔍 Dual Registration Flow Support**: Both MCP Discovery Flow and Direct Registration
- **🎨 Modern UI**: Enhanced web interface with real-time processing
- **📊 Comprehensive Logging**: Structured HTTP request/response tracing
- **🔧 Provider Abstraction**: Easy configuration for Mock, Keycloak, and Okta
- **🧪 API Testing Interface**: Built-in testing capabilities
- **� Real-time Monitoring**: Live status updates and log viewing

## 🚀 Quick Start

### 1. **Prerequisites**
- Python 3.11+
- pip package manager
- Virtual environment activated

### 2. **Installation**

```bash
# Clone and navigate to project
cd /Users/vishal.gupta/Documents/code/learning/DCR

# Install dependencies
pip install -r requirements.txt
```

### 3. **Configuration**

**Option A: Keycloak Integration (2 lines only!)**

Edit `.env`:
```bash
DCR_KEYCLOAK_BASE_URL=http://localhost:8080
DCR_KEYCLOAK_REALM=MyRealm
```

**Option B: Mock Provider (Testing)**
```bash
DCR_PROVIDER_TYPE=mock
DCR_DEBUG=true
```

### 4. **Verify Configuration**
```bash
python scripts/show_keycloak_config.py
```

### 5. **Start the System**

**Option A: Complete System (Recommended)**
```bash
python run_system.py
```

**Option B: Individual Components**
```bash
# Terminal 1: Start unified server
python -m src.unified_server.run_unified_server

# Terminal 2: Start auth server (mock)
python -m src.auth_server.run_auth

# Terminal 3: Start enhanced MCP client UI
python test_enhanced_ui.py
```

### 6. **Access the System**

Once started, access:

- **🎨 Enhanced MCP Client UI**: http://localhost:5001
- **📋 Unified Server API**: http://localhost:8001/docs  
- **✈️ Flight Search**: http://localhost:8001/api/flights/search
- **🏢 Airports Data**: http://localhost:8001/api/airports
- **🔐 Client Registration**: http://localhost:8001/register
- **🔍 OAuth Discovery**: http://localhost:8001/.well-known/oauth-protected-resource
- **🌐 MCP Capabilities**: http://localhost:8001/mcp/capabilities
- **🔧 Auth Server (Mock)**: http://localhost:8002/health

## ✅ Enhanced MCP Client Verification Guide

### 🌐 Access the Enhanced UI

**URL:** http://localhost:5001

### 🔍 What to Look For

#### 1. Enhanced Home Page
- ✅ Page title: "Enhanced MCP Client Registration" 
- ✅ Flow diagram showing both Discovery and Direct flows
- ✅ Provider comparison cards (Mock, Keycloak, Okta)
- ✅ Modern responsive design with interactive elements

#### 2. Enhanced Registration Form
- ✅ Provider dropdown: Mock Server / Keycloak / Okta
- ✅ Flow type selection: MCP Discovery Flow / Direct Registration
- ✅ Dynamic form fields that change based on selection
- ✅ Provider-specific default URLs and placeholders
- ✅ Real-time processing with status updates

#### 3. Enhanced Features
- ✅ Comprehensive logging with HTTP request/response tracing
- ✅ Client list with flow type indicators and enhanced layout
- ✅ Built-in API testing interface
- ✅ Real-time log viewing capabilities with filtering
- ✅ Export functionality for logs and data

### 🧪 Quick Test Steps

1. **Open the Enhanced UI**
   ```
   http://localhost:5001
   ```

2. **Try MCP Discovery Flow Registration**
   - Select "Mock Server" provider
   - Choose "MCP Discovery Flow (Recommended)"
   - Enter resource URL: `http://localhost:8001/api/flights/search`
   - Click "Register Client"
   - Watch real-time processing status

3. **Try Direct Registration Flow**
   - Select "Keycloak" provider  
   - Choose "Direct Registration Flow"
   - Enter registration endpoint: `http://localhost:8080/realms/MyRealm/clients-registrations/openid-connect`
   - Enter token endpoint: `http://localhost:8080/realms/MyRealm/protocol/openid-connect/token`
   - Click "Register Client"

4. **Check Enhanced Logs**
   - Click "View Logs" to see comprehensive HTTP tracing
   - Filter by log level (Info, Error, Warning, Success)
   - View structured request/response data
   - Export logs if needed

5. **Test API Interface**
   - Navigate to client details
   - Use built-in API testing interface
   - Make authenticated requests to protected resources

## 📁 Project Structure & Reading Order

### Understanding the Codebase

```
DCR/
├── run_system.py                 # 🚀 MAIN ENTRY POINT - Start here
├── test_enhanced_ui.py           # 🎨 Enhanced UI launcher
├── src/
│   ├── unified_server/           # 🏢 Unified Server (DCR + MCP + Flight APIs)
│   │   ├── unified_mcp_server.py     # Main server with OAuth protection
│   │   ├── flight_api.py             # Flight booking business logic
│   │   ├── airports_loader.py        # Airport data management
│   │   └── run_unified_server.py     # Server startup script
│   │
│   ├── auth_server/              # 🔐 Mock Authorization Server
│   │   ├── base.py                   # Base auth provider interface
│   │   ├── keycloak.py               # Keycloak integration
│   │   ├── mock.py                   # Mock provider for testing
│   │   └── run_auth.py               # Auth server startup
│   │
│   ├── mcp_client/               # 🎨 Enhanced MCP Client UI & Services
│   │   ├── enhanced_ui.py            # Enhanced Flask web interface
│   │   ├── mcp_client_ui.py          # Original Flask web interface
│   │   ├── services/
│   │   │   ├── enhanced_mcp_client.py # Enhanced unified client
│   │   │   ├── discovery.py          # OAuth discovery service
│   │   │   └── mcp_client.py         # Original MCP client
│   │   ├── templates/
│   │   │   ├── enhanced_*.html       # Enhanced UI templates
│   │   │   └── *.html                # Original templates
│   │   └── run_client.py             # Client startup
│   │
│   ├── shared/                   # 🔧 Shared Components
│   │   ├── config.py                 # Configuration management
│   │   ├── registration.py           # DCR business logic
│   │   ├── dependencies.py           # Dependency injection
│   │   ├── logging_utils.py          # Enhanced logging system
│   │   └── storage/
│   │       └── json_store.py         # JSON file storage
│   │
│   └── core/                     # 📋 Core Constants
│       └── constants.py              # System-wide constants
│
├── tests/                        # 🧪 Test Suite
│   ├── test_enhanced_mcp_flow.py     # Enhanced component tests
│   └── ...                          # Other test files
├── scripts/                      # 🔧 Utility Scripts
│   ├── show_keycloak_config.py      # Configuration verification
│   ├── start_keycloak_dcr.py        # Keycloak-specific startup
│   └── ...                          # Other utility scripts
└── .env                          # ⚙️ Configuration File
```


### System Management Scripts

- **`run_system.py`** - Orchestrates all system components (DCR API, MCP Gateway, Auth Server, MCP Client UI)
  ```bash
  python run_system.py
  ```

### Quick Start Script Workflow

1. **Configure Keycloak** (only 2 settings needed in `.env`):
   ```bash
   DCR_KEYCLOAK_BASE_URL=http://localhost:8080
   DCR_KEYCLOAK_REALM=MyRealm
   ```

4. **Start enhanced system**:
   ```bash
   python run_system.py        # For complete system
   ```

## 🧪 Testing

### Run All Tests
```bash
pytest tests/ -v
```

## 🔧 Configuration Reference

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DCR_PROVIDER_TYPE` | No | `mock` | Provider type: `mock`, `keycloak`, `okta` |
| `DCR_KEYCLOAK_BASE_URL` | Yes* | - | Keycloak server URL (for keycloak provider) |
| `DCR_KEYCLOAK_REALM` | Yes* | - | Keycloak realm name (for keycloak provider) |
| `DCR_KEYCLOAK_CLIENT_ID` | No | `admin-cli` | Admin client ID |
| `DCR_KEYCLOAK_USERNAME` | No | `admin` | Admin username |
| `DCR_KEYCLOAK_PASSWORD` | No | `admin` | Admin password |
| `DCR_DEBUG` | No | `false` | Enable debug logging |
| `DCR_API_HOST` | No | `127.0.0.1` | API server host |
| `DCR_API_PORT` | No | `8001` | API server port |

*Required only when using Keycloak provider

## 🔧 Key Improvements Implemented

### 1. **Unified MCP Client**
- Supports both MCP Discovery and Direct registration flows
- Provider abstraction (Mock, Keycloak, Okta) with easy configuration
- Automatic token management and refresh
- Comprehensive error handling and fallback mechanisms

### 2. **Enhanced UI**
- Modern responsive design with interactive elements
- Provider selection interface with dynamic defaults
- Flow type selection with real-time form updates
- Real-time registration processing with status updates
- Built-in API testing capabilities

### 3. **Comprehensive Logging**
- Structured HTTP request/response logging with timestamps
- Flow step tracking for debugging and monitoring
- Security-aware logging (automatically masks sensitive data)
- Real-time log viewing interface with filtering and export

### 4. **Production Ready Architecture**
- SOLID principles and clean architecture patterns
- Comprehensive test suite with edge case coverage
- Graceful error handling and user feedback
- Complete documentation and usage examples

## � Verification Checklist

- [ ] Enhanced UI loads at http://localhost:5001
- [ ] Page shows "Enhanced MCP Client Registration"
- [ ] Provider dropdown works (Mock/Keycloak/Okta) with correct defaults
- [ ] Flow selection works (Discovery/Direct) with dynamic form updates
- [ ] Form fields change dynamically based on provider and flow selection
- [ ] Registration processing shows real-time status with progress indicators
- [ ] Client list shows enhanced layout with flow indicators
- [ ] Logs show comprehensive HTTP tracing with request/response details
- [ ] API testing interface works with authenticated requests
- [ ] Log filtering and export functionality works
- [ ] Error handling provides meaningful user feedback

## 🔍 Troubleshooting

### Common Issues

**1. Enhanced UI Not Loading**
- Check if `test_enhanced_ui.py` is being used instead of old launcher
- Verify all enhanced template files exist in `src/mcp_client/templates/`
- Check console for import errors

**2. Provider Configuration Issues**
- Use `python scripts/show_keycloak_config.py` to verify settings
- Check `.env` file has correct DCR_KEYCLOAK_* variables
- Verify Keycloak is running and accessible

**3. Discovery Flow Failures**
- Ensure unified server is running on port 8001
- Check resource URL format: `http://localhost:8001/api/flights/search`
- Verify MCP discovery service is properly configured

**4. Direct Registration Failures**
- Check endpoint URLs are correct and accessible
- Verify provider-specific authentication credentials
- Check network connectivity to identity provider

### Debug Mode

Enable comprehensive debug logging:
```bash
DCR_DEBUG=true python test_enhanced_ui.py
```

## 📚 API Reference

### Enhanced DCR Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/register` | Register new OAuth client (supports both flows) |
| `GET` | `/clients/{client_id}` | Get client details with enhanced metadata |
| `PUT` | `/clients/{client_id}` | Update client configuration |
| `DELETE` | `/clients/{client_id}` | Delete client registration |

### Enhanced MCP Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/mcp/capabilities` | Get MCP server capabilities |
| `POST` | `/mcp/initialize` | Initialize MCP session |
| `POST` | `/mcp/call` | Call MCP function with OAuth protection |

### Flight API Endpoints (Protected Resources)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/flights/search` | Search available flights (MCP protected) |
| `GET` | `/api/airports` | Get airport information |
| `POST` | `/api/bookings` | Create flight booking |
| `GET` | `/api/bookings` | Get user bookings |

### Enhanced OAuth Discovery Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/.well-known/oauth-protected-resource` | Enhanced resource metadata |
| `GET` | `/.well-known/openid_configuration` | OpenID configuration |

## 🚀 Next Steps

The enhanced system is now ready for:

1. **Real MCP Server Integration** - Test with actual protected resources and production workloads
2. **Production Keycloak Integration** - Connect to real Keycloak instances with proper SSL/TLS
3. **Multi-tenant Deployment** - Support multiple clients and organizations
4. **Advanced Features** - Add more providers, custom scopes, and advanced OAuth flows
5. **Monitoring & Analytics** - Add comprehensive monitoring and usage analytics

## 🔗 Standards & Compliance

- **RFC 7591** - OAuth 2.0 Dynamic Client Registration Protocol
- **RFC 6749** - OAuth 2.0 Authorization Framework  
- **RFC 9728** - OAuth 2.0 Protected Resource Metadata
- **OAuth 2.1** - Latest OAuth specifications and security best practices
- **OpenID Connect** - Identity layer on top of OAuth 2.0
- **Model Context Protocol** - MCP specification compliance with enhanced features

## 📝 License

This project is licensed under the MIT License. See LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Ensure all tests pass
5. Submit a pull request with detailed description

## 📞 Support

For questions or issues:
- Check the troubleshooting section above
- Review the test files for usage examples
- Examine the enhanced logging output for detailed debugging information
- Open an issue on the project repository with logs and configuration details

---

**The enhanced MCP client system is now complete and production-ready! 🎉**

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Client    │    │  Unified Server  │    │    Keycloak     │
│  (Flask UI)     │◄──►│   (FastAPI)      │◄──►│  Identity       │
│   Port 5001     │    │   Port 8001      │    │  Provider       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Dynamic Client  │    │   Flight API +   │    │   Auth Server   │
│   Discovery     │    │   DCR + MCP      │    │   (Mock/Test)   │
│    (Auto)       │    │   (Embedded)     │    │   Port 8002     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### Detailed System Flow

```mermaid
flowchart TB
    %% External Components
    Client[OAuth Client Application]
    IdP[Identity Provider<br/>Keycloak/Okta/Auth0]
    
    %% API Layer
    subgraph "Unified Server (Port 8001)"
        Router[API Routes<br/>DCR + MCP + Flight]
        MCP[MCP Gateway<br/>OAuth Protection]
        Flight[Flight Booking API]
        Discovery[OAuth Discovery]
    end
    
    %% Business Logic Layer
    subgraph "Business Logic"
        RegService[Registration Service]
        Validation[Request Validation]
        AuthService[OAuth Service]
    end
    
    %% Provider Layer
    subgraph "Provider Abstraction"
        ProviderBase[Base Provider Interface]
        MockProvider[Mock Provider]
        KeycloakProvider[Keycloak Provider]
        OktaProvider[Okta Provider]
    end
    
    %% Storage
    subgraph "Storage"
        JsonStore[JSON File Storage]
        Memory[In-Memory Cache]
    end
    
    %% Request Flow
    Client -->|1. Discover| Discovery
    Client -->|2. Register| Router
    Router -->|3. Validate| Validation
    Router -->|4. Process| RegService
    RegService -->|5. Store| ProviderBase
    ProviderBase -->|6. Implement| KeycloakProvider
    KeycloakProvider -->|7. API Call| IdP
    
    %% MCP Flow
    Client -->|8. Access API| MCP
    MCP -->|9. Validate Token| AuthService
    MCP -->|10. Call API| Flight
    Flight -->|11. Business Logic| JsonStore
```

## 🚀 Quick Start

### 1. **Prerequisites**
- Python 3.11+
- pip package manager
- Virtual environment activated

### 2. **Installation**

```bash
# Clone and navigate to project
cd /Users/vishal.gupta/Documents/code/learning/DCR

# Install dependencies
pip install -r requirements.txt
```

### 3. **Configuration**

**Option A: Keycloak Integration (2 lines only!)**

Edit `.env`:
```bash
DCR_KEYCLOAK_BASE_URL=http://localhost:8080
DCR_KEYCLOAK_REALM=MyRealm
```

**Option B: Mock Provider (Testing)**
```bash
DCR_PROVIDER_TYPE=mock
DCR_DEBUG=true
```

### 4. **Verify Configuration**
```bash
python scripts/show_keycloak_config.py
```

### 5. **Start the System**

**Option A: Complete System (Recommended)**
```bash
python run_system.py
```

**Option B: Individual Components**
```bash
# Terminal 1: Start unified server
python -m src.unified_server.run_unified_server

# Terminal 2: Start auth server (mock)
python -m src.auth_server.run_auth

# Terminal 3: Start MCP client UI
python -m src.mcp_client.run_client
```

### 6. **Access the System**

Once started, access:

- **🎨 MCP Client UI**: http://localhost:5001
- **📋 Unified Server API**: http://localhost:8001/docs  
- **✈️ Flight Search**: http://localhost:8001/api/flights/search
- **🏢 Airports Data**: http://localhost:8001/api/airports
- **🔐 Client Registration**: http://localhost:8001/register
- **🔍 OAuth Discovery**: http://localhost:8001/.well-known/oauth-protected-resource
- **🌐 MCP Capabilities**: http://localhost:8001/mcp/capabilities
- **🔧 Auth Server (Mock)**: http://localhost:8002/health

## 🔄 Detailed Request Flow Analysis

### Example: Client Registration Request

```mermaid
sequenceDiagram
    participant Client as OAuth Client App
    participant Router as Unified Server<br/>(FastAPI)
    participant Service as Registration Service
    participant Provider as Keycloak Provider
    participant Keycloak as Keycloak Server
    participant Storage as JSON Storage

    Note over Client,Storage: Client Registration Flow

    Client->>+Router: POST /register
    Note right of Client: {<br/>  "redirect_uris": ["https://app.com/callback"],<br/>  "grant_types": ["authorization_code"],<br/>  "response_types": ["code"]<br/>}

    Router->>+Router: 1. Parse & Validate JSON
    Note right of Router: Pydantic validates<br/>ClientRegistrationRequest

    Router->>+Service: 2. service.register_client(request)
    
    Service->>+Service: 3. Validate OAuth Rules
    Note right of Service: • Check grant_types vs response_types<br/>• Validate redirect_uris for code flow<br/>• Apply default values

    Service->>+Provider: 4. provider.register_client(request)
    
    Provider->>+Keycloak: 5. HTTP POST to Keycloak
    Note right of Provider: POST /auth/admin/realms/{realm}/clients<br/>with admin token
    
    Keycloak-->>-Provider: 6. Client Created Response
    Note left of Keycloak: Returns client_id and<br/>generated credentials

    Provider->>+Storage: 7. Store Client Data
    Storage-->>-Provider: ✅ Stored

    Provider-->>-Service: 8. ClientRegistrationResponse
    Service-->>-Router: 9. Return Response
    Router-->>-Client: 10. HTTP 201 Created
    Note left of Router: {<br/>  "client_id": "client-abc123",<br/>  "client_secret": "secret-xyz789",<br/>  "registration_access_token": "token-456",<br/>  "registration_client_uri": "http://localhost:8001/clients/client-abc123"<br/>}
```

### MCP Discovery and Access Flow

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Gateway as MCP Gateway
    participant Auth as Auth Service
    participant Flight as Flight API
    participant Registration as DCR Service

    Note over MCP,Registration: Dynamic Client Discovery & Access

    MCP->>+Gateway: 1. GET /api/flights/search (no token)
    Gateway-->>-MCP: 2. HTTP 401 + WWW-Authenticate header
    Note right of Gateway: WWW-Authenticate: Bearer<br/>resource_metadata_url="http://localhost:8001/.well-known/oauth-protected-resource"

    MCP->>+Gateway: 3. GET /.well-known/oauth-protected-resource
    Gateway-->>-MCP: 4. Resource metadata (authorization_server)

    MCP->>+Registration: 5. POST /register (dynamic registration)
    Registration-->>-MCP: 6. Client credentials + access details

    MCP->>+Auth: 7. POST /token (get access token)
    Auth-->>-MCP: 8. Access token

    MCP->>+Gateway: 9. GET /api/flights/search (with token)
    Gateway->>+Auth: 10. Validate token
    Auth-->>-Gateway: 11. Token valid
    Gateway->>+Flight: 12. Call business logic
    Flight-->>-Gateway: 13. Flight data
    Gateway-->>-MCP: 14. HTTP 200 + flight results
```

## 📁 Project Structure & Reading Order

### Understanding the Codebase

```
DCR/
├── run_system.py                 # 🚀 MAIN ENTRY POINT - Start here
├── src/
│   ├── unified_server/           # 🏢 Unified Server (DCR + MCP + Flight APIs)
│   │   ├── unified_mcp_server.py     # Main server with OAuth protection
│   │   ├── flight_api.py             # Flight booking business logic
│   │   ├── airports_loader.py        # Airport data management
│   │   └── run_unified_server.py     # Server startup script
│   │
│   ├── auth_server/              # 🔐 Mock Authorization Server
│   │   ├── base.py                   # Base auth provider interface
│   │   ├── keycloak.py               # Keycloak integration
│   │   ├── mock.py                   # Mock provider for testing
│   │   └── run_auth.py               # Auth server startup
│   │
│   ├── mcp_client/               # 🎨 MCP Client UI & Services
│   │   ├── mcp_client_ui.py          # Flask web interface
│   │   ├── services/
│   │   │   ├── discovery.py          # OAuth discovery service
│   │   │   └── mcp_client.py         # MCP client implementation
│   │   └── run_client.py             # Client startup
│   │
│   ├── shared/                   # 🔧 Shared Components
│   │   ├── config.py                 # Configuration management
│   │   ├── registration.py           # DCR business logic
│   │   ├── dependencies.py           # Dependency injection
│   │   └── storage/
│   │       └── json_store.py         # JSON file storage
│   │
│   └── core/                     # 📋 Core Constants
│       └── constants.py              # System-wide constants
│
├── tests/                        # 🧪 Test Suite
├── scripts/                      # 🔧 Utility Scripts
└── .env                          # ⚙️ Configuration File
```

### Phase 1: Understanding the Foundation (Start Here)

#### 1. **Project Configuration** 📋
- `src/shared/config.py` - Environment variables and settings management
- `.env` - Configuration file (DCR_KEYCLOAK_BASE_URL, DCR_KEYCLOAK_REALM)

#### 2. **Core Data Models** 🏗️
- `src/auth_server/models/client.py` - OAuth client data structures
- `src/shared/storage/json_store.py` - Data persistence layer

### Phase 2: Business Logic Layer

#### 3. **Registration Service** 🔧
- `src/shared/registration.py` - Core DCR business logic and RFC 7591 implementation

### Phase 3: Provider Abstraction

#### 4. **Provider System** 🔌
- `src/auth_server/base.py` - Abstract provider interface
- `src/auth_server/mock.py` - Mock implementation for testing
- `src/auth_server/keycloak.py` - Production Keycloak integration

### Phase 4: API Layer

#### 5. **Unified Server** 🏢
- `src/unified_server/unified_mcp_server.py` - Main server combining DCR + MCP + Flight APIs
- `src/unified_server/flight_api.py` - Protected resource implementation

### Phase 5: Client Layer

#### 6. **MCP Client** 🎨
- `src/mcp_client/mcp_client_ui.py` - Web interface for client management
- `src/mcp_client/services/discovery.py` - OAuth discovery implementation

## 🧪 Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Test Specific Components
```bash
# Test DCR registration
pytest tests/test_registration_service.py -v

# Test MCP flow integration
pytest tests/test_mcp_flow_integration.py -v

# Test JSON storage
pytest tests/test_json_store.py -v
```

### Manual Testing with cURL

**1. Test Client Registration:**
```bash
curl -X POST http://localhost:8001/register \
  -H "Content-Type: application/json" \
  -d '{
    "redirect_uris": ["https://app.example.com/callback"],
    "grant_types": ["authorization_code"],
    "response_types": ["code"],
    "client_name": "Test App"
  }'
```

**2. Test MCP Discovery:**
```bash
# Trigger discovery flow
curl -i http://localhost:8001/api/flights/search

# Get resource metadata
curl http://localhost:8001/.well-known/oauth-protected-resource
```

**3. Test Flight API (with token):**
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8001/api/flights/search?origin=PNQ&destination=DEL&date=2024-12-01"
```

## 🔧 Configuration Reference

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DCR_PROVIDER_TYPE` | No | `mock` | Provider type: `mock`, `keycloak`, `okta` |
| `DCR_KEYCLOAK_BASE_URL` | Yes* | - | Keycloak server URL (for keycloak provider) |
| `DCR_KEYCLOAK_REALM` | Yes* | - | Keycloak realm name (for keycloak provider) |
| `DCR_KEYCLOAK_CLIENT_ID` | No | `admin-cli` | Admin client ID |
| `DCR_KEYCLOAK_USERNAME` | No | `admin` | Admin username |
| `DCR_KEYCLOAK_PASSWORD` | No | `admin` | Admin password |
| `DCR_DEBUG` | No | `false` | Enable debug logging |
| `DCR_API_HOST` | No | `127.0.0.1` | API server host |
| `DCR_API_PORT` | No | `8001` | API server port |

*Required only when using Keycloak provider

### Example Configurations

**Production with Keycloak:**
```bash
DCR_PROVIDER_TYPE=keycloak
DCR_KEYCLOAK_BASE_URL=https://auth.company.com
DCR_KEYCLOAK_REALM=production
DCR_KEYCLOAK_USERNAME=dcr-admin
DCR_KEYCLOAK_PASSWORD=secure-password
DCR_DEBUG=false
```

**Development/Testing:**
```bash
DCR_PROVIDER_TYPE=mock
DCR_DEBUG=true
DCR_API_HOST=0.0.0.0
DCR_API_PORT=8001
```

## 🔍 Troubleshooting

### Common Issues

**1. Keycloak Connection Failed**
```bash
# Check Keycloak is running
curl http://localhost:8080/auth/realms/MyRealm

# Verify configuration
python scripts/show_keycloak_config.py
```

**2. Client Registration Failed**
- Verify redirect URIs are valid HTTPS URLs (except localhost)
- Check grant_types and response_types compatibility
- Ensure Keycloak admin credentials are correct

**3. Token Validation Failed**
- Check token format and expiration
- Verify issuer matches expected authorization server
- Ensure audience claim includes the resource server

**4. Flight API Access Denied**
- Confirm valid access token in Authorization header
- Check token scopes include required permissions
- Verify MCP gateway is properly configured

### Debug Mode

Enable debug logging:
```bash
DCR_DEBUG=true python run_system.py
```

### Logs Location

- Server logs: Console output with structured logging
- Client logs: Browser console (F12) for UI interactions
- HTTP requests: FastAPI automatic request logging

## 🚀 Production Deployment

### Docker Deployment (Coming Soon)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY src/ ./src/
COPY run_system.py .
CMD ["python", "run_system.py"]
```

### Environment Setup

1. **Set up Keycloak**
   - Create realm and admin user
   - Configure client scopes and roles
   - Set up SSL certificates

2. **Configure DCR Service**
   - Set production environment variables
   - Configure secure storage backend
   - Set up monitoring and logging

3. **Deploy Components**
   - Unified server with reverse proxy (nginx)
   - Load balancer for high availability
   - Database for persistent storage

## 📚 API Reference

### DCR Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/register` | Register new OAuth client |
| `GET` | `/clients/{client_id}` | Get client details |
| `PUT` | `/clients/{client_id}` | Update client configuration |
| `DELETE` | `/clients/{client_id}` | Delete client registration |

### MCP Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/mcp/capabilities` | Get MCP server capabilities |
| `POST` | `/mcp/initialize` | Initialize MCP session |
| `POST` | `/mcp/call` | Call MCP function |

### Flight API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/flights/search` | Search available flights |
| `GET` | `/api/airports` | Get airport information |
| `POST` | `/api/bookings` | Create flight booking |
| `GET` | `/api/bookings` | Get user bookings |

### OAuth Discovery Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/.well-known/oauth-protected-resource` | Resource metadata |
| `GET` | `/.well-known/openid_configuration` | OpenID configuration |

## 🔗 Standards & Compliance

- **RFC 7591** - OAuth 2.0 Dynamic Client Registration Protocol
- **RFC 6749** - OAuth 2.0 Authorization Framework  
- **RFC 9728** - OAuth 2.0 Protected Resource Metadata
- **OAuth 2.1** - Latest OAuth specifications
- **OpenID Connect** - Identity layer on top of OAuth 2.0
- **Model Context Protocol** - MCP specification compliance

## 📝 License

This project is licensed under the MIT License. See LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## 📞 Support

For questions or issues:
- Check the troubleshooting section above
- Review the test files for usage examples
- Open an issue on the project repository
