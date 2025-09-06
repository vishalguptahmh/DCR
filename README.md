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
- **🎨 Web Interface** - Flask-based UI for client management and API testing

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Client    │    │   DCR API Server │    │    Keycloak     │
│  (Flask UI)     │◄──►│   (FastAPI)      │◄──►│  Identity       │
│   Port 5001     │    │   Port 8000      │    │  Provider       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Gateway   │    │   Flight API     │    │   Auth Server   │
│ (OAuth Gateway) │    │ (Business Logic) │    │   (Mock/Test)   │
│   Port 8001     │    │   (Embedded)     │    │   Port 8002     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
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

For **Keycloak Integration** (only 2 settings needed!):

Edit `.env`:
```bash
DCR_PROVIDER_TYPE=keycloak
DCR_KEYCLOAK_BASE_URL=http://localhost:8080
DCR_KEYCLOAK_REALM=MyRealm
```

For **Mock Testing**:
```bash
DCR_PROVIDER_TYPE=mock
```

### 4. **Verify Configuration**
```bash
python scripts/show_keycloak_config.py
```

### 5. **Test Integration** (for Keycloak)
```bash
python scripts/test_keycloak_integration.py
```

### 6. **Start Complete System**
```bash
python run_system.py
```

### 7. **Access the Application**
- **Web Interface**: http://localhost:5001
- **API Documentation**: http://localhost:8000/docs
- **MCP Gateway**: http://localhost:8001/docs
- **Auth Server**: http://localhost:8002/health

## � OAuth 2.1 Workflow

### 1. Client Registration
1. Navigate to http://localhost:5001
2. Click "Register New Client"
3. Fill in client details:
   - **Provider**: Choose from Mock, Keycloak, or Okta
   - **Client Name**: Human-readable identifier
   - **Redirect URIs**: OAuth callback URLs (one per line)
   - **Grant Types**: authorization_code, client_credentials, refresh_token
   - **Response Types**: code, token
   - **Scopes**: flight:read, flight:book, openid, profile
4. Submit form to receive client credentials

### 2. Token Acquisition
1. Go to client details page
2. Click "Request Token"
3. Select grant type and scopes
4. Receive access token for API calls

### 3. Protected API Access
1. Use "Test API Call" feature
2. Enter access token and API endpoint
3. Send requests to flight booking services:
   - `GET /flights/search` - Search available flights
   - `POST /flights/book` - Book a flight
   - `GET /bookings` - List user bookings
4. View formatted JSON responses

## �📁 Project Structure

```
DCR/
├── .env                    # Configuration (2 lines for Keycloak!)
├── run_system.py           # Main system orchestrator
├── src/                    # Source code
│   ├── api_server/         # DCR API Server (FastAPI)
│   │   ├── constants.py    # API server constants
│   │   ├── main.py         # FastAPI application
│   │   ├── routes.py       # API endpoints
│   │   └── run_api.py      # Server launcher
│   ├── auth_server/        # Identity providers (Keycloak, Okta, Mock)
│   │   ├── constants.py    # Auth server constants
│   │   ├── keycloak.py     # Keycloak provider
│   │   ├── okta.py         # Okta provider
│   │   ├── mock.py         # Mock provider
│   │   └── run_auth.py     # Auth server launcher
│   ├── mcp_server/         # OAuth Gateway & Flight API
│   │   ├── constants.py    # MCP server constants
│   │   ├── gateway.py      # OAuth-protected gateway
│   │   ├── flight_api.py   # Business logic
│   │   ├── flight_service.py # Flight data service
│   │   └── run_server.py   # Gateway launcher
│   ├── mcp_client/         # Flask UI for client management
│   │   ├── constants.py    # UI constants
│   │   ├── mcp_client_ui.py # Flask application
│   │   ├── templates/      # Jinja2 templates
│   │   │   ├── base.html   # Base template
│   │   │   ├── index.html  # Home page
│   │   │   ├── register.html # Registration form
│   │   │   ├── client_list.html # Client listing
│   │   │   └── client_details.html # Client details
│   │   └── run_client.py   # Flask launcher
│   └── shared/             # Common utilities and storage
│       ├── config.py       # Configuration management
│       ├── dependencies.py # Dependency injection
│       ├── registration.py # Registration service
│       └── storage/        # JSON persistence layer
│           └── json_store.py # Client data storage
├── tests/                  # Comprehensive test suite (150+ tests)
│   ├── test_api.py         # API endpoint tests
│   ├── test_integration.py # Integration tests
│   ├── test_models.py      # Data model tests
│   ├── test_json_store.py  # Storage tests
│   └── test_*.py           # Additional test modules
├── scripts/                # Utility scripts
│   ├── show_keycloak_config.py     # View all computed URLs
│   ├── test_keycloak_integration.py # Test Keycloak provider
│   ├── start_keycloak_dcr.py       # Start with Keycloak
│   └── test_dcr_api_keycloak.py    # API integration tests
├── htmlcov/                # Test coverage reports
├── CONSTANTS_REFERENCE.md  # Constants documentation
└── docs/                   # Documentation
```

## 🔑 Keycloak Configuration

The system automatically computes all Keycloak URLs from just 2 settings:

**Input (`.env`):**
```bash
DCR_KEYCLOAK_BASE_URL=http://localhost:8080
DCR_KEYCLOAK_REALM=MyRealm
```

**Auto-Generated URLs:**
- Registration: `http://localhost:8080/realms/MyRealm/clients-registrations/openid-connect`
- Token: `http://localhost:8080/realms/MyRealm/protocol/openid-connect/token`  
- JWKS: `http://localhost:8080/realms/MyRealm/protocol/openid-connect/certs`
- Well-known: `http://localhost:8080/realms/MyRealm/.well-known/openid-configuration`
- And more...

### Enable DCR in Keycloak

1. **Admin Console**: http://localhost:8080
2. **Realm Settings** → **Client Registration** → **Client Policies**
3. **Configure trusted hosts** or disable policy for testing
4. **Optional**: Create initial access token

## 🧪 Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Test Keycloak Integration
```bash
python scripts/test_keycloak_integration.py
```

### Test Coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

## 🌐 API Endpoints

### DCR API Server (Port 8000)
- `POST /register` - Register new OAuth client (RFC 7591)
- `GET /clients/{client_id}` - Retrieve client info  
- `PUT /clients/{client_id}` - Update client configuration
- `DELETE /clients/{client_id}` - Delete client
- `GET /health` - Health check
- `GET /docs` - API documentation (Swagger)

### MCP Gateway (Port 8001) - OAuth Protected
All endpoints require valid OAuth access token with appropriate scopes:

#### Flight Services:
- `GET /flights/search` - Search available flights (scope: flight:read)
- `POST /flights/book` - Book a flight (scope: flight:book)
- `GET /bookings` - List user bookings (scope: flight:read)
- `DELETE /bookings/{booking_id}` - Cancel booking (scope: flight:book)

#### System Endpoints:
- `GET /health` - Health check (public)
- `GET /docs` - API documentation (public)
- `GET /` - API information (public)

#### Example API Calls:
```bash
# Search flights (requires flight:read scope)
curl -H "Authorization: Bearer YOUR_TOKEN" \
     "http://localhost:8001/flights/search?origin=PNQ&destination=DEL"

# Book flight (requires flight:book scope)
curl -X POST -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"flight_id":"VG123","passenger_name":"John Doe","email":"john@example.com"}' \
     "http://localhost:8001/flights/book"
```

### MCP Client UI (Port 5001)
- `/` - Home page with client overview
- `/register` - Client registration form
- `/clients` - Client management interface
- `/clients/{client_id}` - Client details and token management

### Auth Server (Port 8002) - Mock Provider
- `GET /health` - Health check
- `GET /oauth/authorize` - Authorization endpoint
- `POST /oauth/token` - Token endpoint
- `POST /oauth/introspect` - Token introspection

## 🧪 Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Test Categories
```bash
# Unit tests
pytest tests/test_models.py -v

# Integration tests  
pytest tests/test_integration.py -v

# API tests
pytest tests/test_api.py -v

# Storage tests
pytest tests/test_json_store.py -v

# MCP Gateway tests
pytest tests/test_mcp_gateway.py -v

# Client UI tests
pytest tests/test_mcp_client_ui.py -v
```

### Test Keycloak Integration
```bash
python scripts/test_keycloak_integration.py
```

### Test Coverage
```bash
pytest tests/ --cov=src --cov-report=html
# View results: open htmlcov/index.html
```

### Development Mode Testing
```bash
# Run system in development mode with debug logging
python run_system.py  # Already includes debug mode
```

## 🗄️ Data Storage

### JSON Client Store
- **Location**: `clients.json` (root directory)
- **Features**:
  - Atomic file operations for concurrent access
  - Automatic backup creation (`clients.json.backup`)
  - Data validation and error handling
  - Thread-safe operations

### Client Data Schema
```json
{
  "client_id": "dcr_client_abc123",
  "client_secret": "secret_value_here", 
  "client_name": "My Test Application",
  "provider": "mock|keycloak|okta",
  "grant_types": ["authorization_code", "client_credentials"],
  "response_types": ["code"],
  "redirect_uris": ["https://example.com/callback"],
  "scope": "flight:read flight:book openid profile",
  "application_type": "web",
  "token_endpoint_auth_method": "client_secret_basic",
  "client_id_issued_at": "2024-01-15T10:30:00Z",
  "status": "active",
  "registration_access_token": "optional_management_token",
  "registration_client_uri": "https://provider.com/clients/abc123"
}
```

## 🔧 Configuration Options

### Provider Types
```bash
DCR_PROVIDER_TYPE=keycloak    # Production Keycloak
DCR_PROVIDER_TYPE=okta        # Okta integration  
DCR_PROVIDER_TYPE=mock        # Testing/development
```

### Keycloak Settings
```bash
DCR_KEYCLOAK_BASE_URL=http://localhost:8080     # Required
DCR_KEYCLOAK_REALM=MyRealm                      # Required
DCR_KEYCLOAK_INITIAL_ACCESS_TOKEN=token123      # Optional
DCR_KEYCLOAK_ADMIN_USERNAME=admin               # Optional
DCR_KEYCLOAK_ADMIN_PASSWORD=admin               # Optional
```

### Server Settings
```bash
DCR_HOST=0.0.0.0
DCR_PORT=8000
DCR_DEBUG=true
DCR_LOG_LEVEL=INFO
```

### Advanced Configuration
All configuration is centralized in `src/shared/config.py` and can be overridden with environment variables using the `DCR_` prefix.

## 🎯 Use Cases

1. **OAuth Client Registration** - Dynamic registration with any OAuth provider
2. **API Gateway** - Centralized OAuth token validation and routing
3. **Multi-tenant SaaS** - Customer self-service client registration  
4. **Microservices Security** - OAuth-based service-to-service communication
5. **Identity Provider Testing** - Compare providers (Keycloak vs Okta vs others)

## 📚 Standards Compliance

- **RFC 7591** - OAuth 2.0 Dynamic Client Registration Protocol
- **RFC 6749** - OAuth 2.0 Authorization Framework  
- **RFC 8252** - OAuth 2.0 for Native Apps
- **OpenID Connect** - Identity layer on OAuth 2.0
- **RFC 6750** - Bearer Token Usage

## 🚀 Production Deployment

### Docker Compose
```yaml
version: '3.8'
services:
  keycloak:
    image: keycloak/keycloak:latest
    ports: ["8080:8080"]
    
  dcr-api:
    build: .
    ports: ["8000:8000"]
    environment:
      - DCR_KEYCLOAK_BASE_URL=http://keycloak:8080
      - DCR_KEYCLOAK_REALM=production
```

### Environment Variables
```bash
# Production settings
DCR_PROVIDER_TYPE=keycloak
DCR_KEYCLOAK_BASE_URL=https://auth.company.com
DCR_KEYCLOAK_REALM=api-clients
DCR_REQUIRE_HTTPS=true
DCR_LOG_LEVEL=INFO
```

## 🔍 Troubleshooting

### Common Issues

1. **"Host not trusted" error (Keycloak)**
   - Configure Keycloak Client Registration policies
   - Add your host to trusted hosts list
   - Or disable the policy for testing

2. **Connection refused**
   - Verify Keycloak is running: `curl http://localhost:8080`
   - Check realm exists: `python scripts/show_keycloak_config.py`
   - Ensure all ports are available (5001, 8000, 8001, 8002)

3. **Registration fails**
   - Create initial access token in Keycloak
   - Check DCR endpoint: `python scripts/test_keycloak_integration.py`
   - Verify provider type in `.env` file

4. **Port conflicts**
   ```bash
   # Check if ports are in use
   lsof -i :5001  # Flask UI
   lsof -i :8000  # API Server
   lsof -i :8001  # MCP Gateway
   lsof -i :8002  # Auth Server
   ```

5. **Missing dependencies**
   ```bash
   pip install -r requirements.txt
   ```

6. **Database/Storage errors**
   ```bash
   # Reset client database
   rm clients.json clients.json.backup
   ```

7. **Template not found (Flask)**
   - Ensure templates are in `src/mcp_client/templates/`
   - Check Flask template directory configuration

8. **Environment variable issues**
   - Check `.env` file exists and has correct format
   - Verify provider type matches your selection
   - Restart system after changing `.env`

### Debug Mode
```bash
# Enable detailed logging (already enabled by default)
DCR_DEBUG=true
DCR_LOG_LEVEL=DEBUG
python run_system.py
```

### Log Information
- **System logs**: Console output with component identification
- **Test coverage**: `htmlcov/index.html`
- **Error details**: Check terminal output for stack traces

### Reset Everything
```bash
# Complete reset for troubleshooting
rm clients.json clients.json.backup
rm -rf htmlcov/
pip install -r requirements.txt
python run_system.py
```

## 📄 License

MIT License - see LICENSE file for details.

## 🤝 Contributing

1. **Code Style**: Black formatting, isort imports
2. **Testing**: Write tests for new features  
3. **Documentation**: Update README for changes
4. **Commits**: Use conventional commit messages

### Development Workflow:
```bash
# 1. Fork the repository
git checkout -b feature/amazing-feature

# 2. Install development dependencies
pip install -r requirements.txt

# 3. Run code quality checks
black src/ tests/
isort src/ tests/
flake8 src/ tests/

# 4. Run full test suite
pytest tests/ -v

# 5. Run system test
python run_system.py

# 6. Commit changes
git commit -m 'Add amazing feature'

# 7. Push to branch
git push origin feature/amazing-feature

# 8. Open Pull Request
```

### Code Quality Standards:
- **Test Coverage**: Maintain 95%+ coverage
- **Documentation**: All public functions documented
- **Type Hints**: Use type annotations
- **Error Handling**: Comprehensive exception handling
- **Logging**: Appropriate log levels and messages

---

**� Ready for production use with any OAuth 2.1/OIDC provider!**

This system demonstrates enterprise-grade OAuth 2.1 Dynamic Client Registration with modern Python frameworks and comprehensive testing. Perfect for learning OAuth flows, testing identity providers, or building production authentication systems.
