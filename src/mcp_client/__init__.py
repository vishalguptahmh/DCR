"""
MCP Client Module

Flask-based web interface for OAuth 2.1 Dynamic Client Registration.
Provides user-friendly interface for client registration, token management, and API testing.
"""

from .mcp_client_ui import create_flask_app, MCPClientService

__all__ = ["create_flask_app", "MCPClientService"]