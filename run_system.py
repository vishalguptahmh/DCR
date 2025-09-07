#!/usr/bin/env python3
"""
🚀 MAIN SYSTEM ORCHESTRATOR - OAuth 2.1 DCR + MCP System
========================================================

This is the MAIN script to run the complete OAuth 2.1 Dynamic Client Registration
system with Model Context Protocol integration using our UNIFIED ARCHITECTURE.

🔧 HOW TO RUN:
-------------
1. Basic usage (runs all components):
   python run_system.py

2. With Keycloak integration:
   # Set provider in .env file:
   DCR_PROVIDER_TYPE=keycloak
   DCR_KEYCLOAK_BASE_URL=http://localhost:8080
   DCR_KEYCLOAK_REALM=MyRealm
   
   # Then run:
   python run_system.py

3. Stop the system:
   Press Ctrl+C to gracefully shutdown all components

🏗️ UNIFIED SYSTEM COMPONENTS:
-----------------------------
- Unified Server: Combined DCR + MCP + Flight APIs (port 8001)
- Auth Server: Mock authorization server for testing (port 8002)
- MCP Client: Flask UI for client registration and management (port 5001)

🌐 AFTER STARTUP, ACCESS:
------------------------
- MCP Client UI: http://localhost:5001
- Unified Server API: http://localhost:8001/docs  
- Flight Search: http://localhost:8001/api/flights/search
- Airports Data: http://localhost:8001/api/airports
- Client Registration: http://localhost:8001/register
- OAuth Discovery: http://localhost:8001/.well-known/oauth-protected-resource
- MCP Capabilities: http://localhost:8001/mcp/capabilities
- Auth Server (Mock): http://localhost:8002/health

📋 PREREQUISITES:
----------------
- Python 3.11+
- Virtual environment activated (.venv)
- Dependencies installed: pip install -r requirements.txt
- Keycloak running (if using keycloak provider): http://localhost:8080

🔍 TROUBLESHOOTING:
------------------
- Port conflicts: Check if ports 5001, 8001, 8002 are available
- Import errors: Ensure you're in the DCR project root directory
- Keycloak issues: Run 'python scripts/test_keycloak_integration.py'
"""

import os
import sys
import time
import signal
import subprocess
from threading import Thread
from pathlib import Path

# Import constants from each component
from src.unified_server.constants import DEFAULT_PORT as UNIFIED_SERVER_PORT
from src.auth_server.constants import DEFAULT_PORT as AUTH_SERVER_PORT
from src.mcp_client.constants import DEFAULT_PORT as MCP_CLIENT_PORT

# Colors for output
BLUE = '\033[94m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
ENDC = '\033[0m'
BOLD = '\033[1m'

def run_component(name: str, script_path: str, port: int, color: str):
    """Run a component in a subprocess."""
    print(f"{color}{BOLD}🚀 Starting {name} on port {port}...{ENDC}")
    
    try:
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).parent)
        
        process = subprocess.Popen(
            [sys.executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            env=env,
            cwd=Path(__file__).parent
        )
        
        # Stream output
        for line in iter(process.stdout.readline, ''):
            if line.strip():
                print(f"{color}[{name}]{ENDC} {line.strip()}")
                
    except Exception as e:
        print(f"{RED}❌ Failed to start {name}: {e}{ENDC}")

def main():
    """Start all system components."""
    print(f"{BOLD}🌟 OAuth 2.1 Dynamic Client Registration + MCP System (UNIFIED){ENDC}")
    print(f"{BOLD}=" * 70 + f"{ENDC}")
    
    components = [
        ("Auth Server", "src/auth_server/run_auth.py", AUTH_SERVER_PORT, YELLOW),
        ("Unified Server", "src/unified_server/run_unified_server.py", UNIFIED_SERVER_PORT, GREEN), 
        ("MCP Client", "src/mcp_client/run_client.py", MCP_CLIENT_PORT, '\033[95m'),  # Purple
    ]
    
    threads = []
    
    try:
        for name, script, port, color in components:
            thread = Thread(
                target=run_component, 
                args=(name, script, port, color),
                daemon=True
            )
            thread.start()
            threads.append(thread)
            time.sleep(2)  # Stagger startup - give more time for unified server
            
        print(f"\n{GREEN}{BOLD}✅ All components started!{ENDC}")
        print(f"\n{BOLD}🌐 Access Points:{ENDC}")
        print(f"� MCP Client UI:           http://localhost:{MCP_CLIENT_PORT}")
        print(f"� Unified Server API:      http://localhost:{UNIFIED_SERVER_PORT}/docs")  
        print(f"✈️  Flight Search:           http://localhost:{UNIFIED_SERVER_PORT}/api/flights/search")
        print(f"🏢 Airports Data:           http://localhost:{UNIFIED_SERVER_PORT}/api/airports")
        print(f"📝 Client Registration:     http://localhost:{UNIFIED_SERVER_PORT}/register")
        print(f"🔍 OAuth Discovery:         http://localhost:{UNIFIED_SERVER_PORT}/.well-known/oauth-protected-resource")
        print(f"� MCP Capabilities:        http://localhost:{UNIFIED_SERVER_PORT}/mcp/capabilities")
        print(f"🔐 Mock Auth Server:        http://localhost:{AUTH_SERVER_PORT}/health")
        print(f"\n{BOLD}🎉 UNIFIED ARCHITECTURE - All APIs on port {UNIFIED_SERVER_PORT}!{ENDC}")
        print(f"\n{YELLOW}Press Ctrl+C to stop all components{ENDC}")
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print(f"\n{YELLOW}🛑 Shutting down all components...{ENDC}")
        
if __name__ == "__main__":
    main()
