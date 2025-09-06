#!/usr/bin/env python3
"""
API Server entry point - FastAPI Dynamic Client Registration server
"""

import os
import sys
import uvicorn

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.api_server.main import app
from src.api_server.constants import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_BASE_URL

if __name__ == '__main__':
    print(f"🔧 Starting API Server (DCR) on {DEFAULT_BASE_URL}")
    uvicorn.run(app, host=DEFAULT_HOST, port=DEFAULT_PORT)
