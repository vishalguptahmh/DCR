"""
MCP Server Module

OAuth-protected gateway server with flight booking API and MCP protocol support.
Provides secure API endpoints with token validation and scope enforcement.
"""

from .gateway import create_mcp_gateway_app, OAuthTokenValidator
from .flight_api import FlightBookingAPI

__all__ = ["create_mcp_gateway_app", "OAuthTokenValidator", "FlightBookingAPI"]
