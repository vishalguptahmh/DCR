#!/usr/bin/env python3
"""
🚀 MAIN SYSTEM ORCHESTRATOR - OAuth 2.1 DCR + MCP System
========================================================

This is the MAIN script to run the complete OAuth 2.1 Dynamic Client Registration
system with Model Context Protocol integration.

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

🏗️ SYSTEM COMPONENTS:
--------------------
- API Server (DCR): FastAPI server for dynamic client registration (port 8000)
- MCP Gateway: OAuth-protected API gateway with flight booking (port 8001) 
- Auth Server: Mock authorization server for testing (port 8002)
- MCP Client: Flask UI for client registration and management (port 5001)

🌐 AFTER STARTUP, ACCESS:
------------------------
- DCR API Documentation: http://localhost:8000/docs
- MCP Client UI: http://localhost:5001
- MCP Gateway API: http://localhost:8001/docs  
- Auth Server (Mock): http://localhost:8002/health

📋 PREREQUISITES:
----------------
- Python 3.11+
- Virtual environment activated (.venv)
- Dependencies installed: pip install -r requirements.txt
- Keycloak running (if using keycloak provider): http://localhost:8080

🔍 TROUBLESHOOTING:
------------------
- Port conflicts: Check if ports 5001, 8000, 8001, 8002 are available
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
from src.api_server.constants import DEFAULT_PORT as API_SERVER_PORT
from src.auth_server.constants import DEFAULT_PORT as AUTH_SERVER_PORT
from src.mcp_server.constants import DEFAULT_PORT as MCP_SERVER_PORT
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
    print(f"{BOLD}🌟 OAuth 2.1 Dynamic Client Registration + MCP System{ENDC}")
    print(f"{BOLD}=" * 60 + f"{ENDC}")
    
    components = [
        ("Auth Server", "src/auth_server/run_auth.py", AUTH_SERVER_PORT, YELLOW),
        ("API Server", "src/api_server/run_api.py", API_SERVER_PORT, BLUE), 
        ("MCP Server", "src/mcp_server/run_server.py", MCP_SERVER_PORT, GREEN),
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
            time.sleep(1)  # Stagger startup
            
        print(f"\n{GREEN}{BOLD}✅ All components started!{ENDC}")
        print(f"\n{BOLD}Access Points:{ENDC}")
        print(f"🌐 MCP Client UI:      http://localhost:{MCP_CLIENT_PORT}")
        print(f"🔧 API Server (DCR):   http://localhost:{API_SERVER_PORT}")  
        print(f"🛡️ MCP Gateway:        http://localhost:{MCP_SERVER_PORT}")
        print(f"🔐 Mock Auth Server:   http://localhost:{AUTH_SERVER_PORT}")
        print(f"\n{YELLOW}Press Ctrl+C to stop all components{ENDC}")
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print(f"\n{YELLOW}🛑 Shutting down all components...{ENDC}")
        
if __name__ == "__main__":
    main()
