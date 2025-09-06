# DCR Scripts Directory

This directory contains utility scripts for the Dynamic Client Registration project.

## Scripts Overview

### System Management
- **`run_system.py`** - Orchestrates all system components (DCR API, MCP Gateway, Auth Server, MCP Client UI)
  ```bash
  python scripts/run_system.py
  ```

### Keycloak Integration
- **`start_keycloak_dcr.py`** - Starts DCR API server configured for Keycloak
  ```bash
  python scripts/start_keycloak_dcr.py
  ```

- **`show_keycloak_config.py`** - Displays computed Keycloak URLs and configuration
  ```bash
  python scripts/show_keycloak_config.py
  ```

- **`test_keycloak_integration.py`** - Tests direct Keycloak provider integration
  ```bash
  python scripts/test_keycloak_integration.py
  ```

- **`test_dcr_api_keycloak.py`** - Tests full DCR API server with Keycloak
  ```bash
  python scripts/test_dcr_api_keycloak.py
  ```

## Quick Start

1. **Configure Keycloak** (only 2 settings needed in `.env`):
   ```bash
   DCR_KEYCLOAK_BASE_URL=http://localhost:8080
   DCR_KEYCLOAK_REALM=MyRealm
   ```

2. **Check configuration**:
   ```bash
   python scripts/show_keycloak_config.py
   ```

3. **Test Keycloak integration**:
   ```bash
   python scripts/test_keycloak_integration.py
   ```

4. **Start DCR server with Keycloak**:
   ```bash
   python scripts/start_keycloak_dcr.py
   ```

5. **Run complete system**:
   ```bash
   python scripts/run_system.py
   ```
