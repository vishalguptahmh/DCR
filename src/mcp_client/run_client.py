#!/usr/bin/env python3
"""
MCP Client entry point - Flask UI for OAuth client registration
"""

import os
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Configure unbuffered output for better logging visibility
os.environ['PYTHONUNBUFFERED'] = '1'

from src.mcp_client import create_flask_app
from src.mcp_client.constants import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_BASE_URL, DEBUG_MODE

if __name__ == '__main__':
    app = create_flask_app()
    
    # Print startup messages with immediate flush
    messages = [
        "=" * 60,
        "🌐 MCP CLIENT UI STARTING",
        f"🌐 URL: {DEFAULT_BASE_URL}",
        f"🌐 Host: {DEFAULT_HOST}:{DEFAULT_PORT}",
        "=" * 60,
        "📝 MCP Client logs will appear here during operations",
        "📁 Log file: mcp_client.log",
        "=" * 60
    ]
    
    for msg in messages:
        print(msg, flush=True)
        
    app.run(host=DEFAULT_HOST, port=DEFAULT_PORT, debug=DEBUG_MODE, use_reloader=False)
