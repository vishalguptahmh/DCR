#!/usr/bin/env python3
"""
Unified MCP Server Entry Point

This server combines:
- Client registration (DCR)
- Flight booking APIs 
- OAuth token validation
- MCP tools for Claude (if fastmcp available)
- HTTP endpoints for dynamic clients

Usage:
    python run_unified_server.py
"""

import os
import sys
import uvicorn

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.unified_server.unified_mcp_server import create_unified_mcp_server

if __name__ == '__main__':
    app = create_unified_mcp_server()
    
    print("🚀 Starting Unified MCP Server")
    print("📍 URL: http://localhost:8001")
    print("📚 API Docs: http://localhost:8001/docs")
    print("🔧 MCP Capabilities: http://localhost:8001/mcp/capabilities")
    print("🔐 OAuth Protected Resource: http://localhost:8001/.well-known/oauth-protected-resource")
    print("📋 Client Registration: POST http://localhost:8001/register")
    print("✈️  Flight Search: GET http://localhost:8001/api/flights/search")
    print("🎫 Flight Booking: POST http://localhost:8001/api/flights/book")
    print("�️  Airports List: GET http://localhost:8001/api/airports")
    print("📍 Airport Details: GET http://localhost:8001/api/airports/{code}")
    print("�🔧 MCP Tool Invocation: POST http://localhost:8001/mcp/invoke/{tool_name}")
    print("📊 Airport Data: 29 airports from airports.json")
    print("-" * 80)
    
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
