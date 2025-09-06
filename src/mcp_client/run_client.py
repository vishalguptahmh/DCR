#!/usr/bin/env python3
"""
MCP Client entry point - Flask UI for OAuth client registration
"""

import os
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.mcp_client import create_flask_app
from src.mcp_client.constants import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_BASE_URL, DEBUG_MODE

if __name__ == '__main__':
    app = create_flask_app()
    print(f"🌐 Starting MCP Client UI on {DEFAULT_BASE_URL}")
    app.run(host=DEFAULT_HOST, port=DEFAULT_PORT, debug=DEBUG_MODE)
