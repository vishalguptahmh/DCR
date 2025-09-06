#!/usr/bin/env python3
"""
MCP Server entry point - OAuth-protected gateway with flight API
"""

import os
import sys
import uvicorn

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.mcp_server import create_mcp_gateway_app
from src.mcp_server.constants import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_BASE_URL

if __name__ == '__main__':
    app = create_mcp_gateway_app()
    print(f"🛡️ Starting MCP Gateway Server on {DEFAULT_BASE_URL}")
    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)
