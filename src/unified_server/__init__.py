"""
Unified MCP Server Module

This module provides a unified server that combines:
- OAuth 2.1 Dynamic Client Registration (DCR)
- Flight booking APIs
- MCP tools and resources for Claude
- HTTP endpoints for dynamic clients

The server replaces both api_server and mcp_server with a single,
unified implementation that handles all functionality.
"""

from .unified_mcp_server import create_unified_mcp_server, UnifiedMCPServer, setup_mcp_tools

__all__ = ["create_unified_mcp_server", "UnifiedMCPServer", "setup_mcp_tools"]
