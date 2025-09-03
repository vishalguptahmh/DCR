# Dynamic Client Registration PoC

A comprehensive proof of concept implementation of Dynamic Client Registration (DCR) following RFC 7591, supporting OAuth 2.1 and OpenID Connect standards.

## Features

- **Multi-Provider Support**: Configurable for Keycloak, Okta, and other OAuth 2.1/OIDC providers
- **RFC 7591 Compliance**: Full implementation of Dynamic Client Registration specification
- **Modern Standards**: OAuth 2.1 and OpenID Connect support
- **Async Architecture**: Built with FastAPI and Uvicorn for high performance
- **Comprehensive Testing**: Full test coverage with pytest
- **Type Safety**: Complete type annotations with mypy support

## Project Structure

```
DCR/
├── src/
│   └── dcr/
│       ├── __init__.py
│       ├── main.py              # FastAPI application entry point
│       ├── config.py            # Configuration management
│       ├── models/              # Pydantic models
│       ├── providers/           # Identity provider implementations
│       ├── client/              # Dynamic client registration logic
│       └── utils/               # Utility functions
├── tests/                       # Comprehensive test suite
├── docs/                        # Documentation
└── pyproject.toml              # Project configuration
```

## Quick Start

1. Install dependencies:
```bash
pip install -e ".[dev]"
```

2. Run tests:
```bash
pytest
```

3. Start the server:
```bash
uvicorn src.dcr.main:app --reload
```
or 
```bash
.venv/bin/python -m uvicorn src.dcr.main:app --host 0.0.0.0 --port 8000
```

## Configuration

The application supports multiple identity providers through configuration. See `src/dcr/config.py` for available options.

## Register client
```bash
curl -X POST http://localhost:8000/register -H "Content-Type: application/json" -d '{"redirect_uris": ["https://example.com/callback"], "grant_types": ["authorization_code"], "response_types": ["code"], "client_name": "My Beautiful Test App"}' | python -m json.tool
```
## Testing

The project follows test-driven development with comprehensive unit and integration tests covering all functionality and edge cases.
