"""
MCP Client Module

Flask-based web interface for OAuth 2.1 Dynamic Client Registration.
Provides user-friendly interface for client registration, token management, and API testing.
"""

# Import both original and enhanced versions
# from .mcp_client_ui import create_flask_app as create_original_app, MCPClientService

from .enhanced_ui import create_enhanced_flask_app, create_flask_app as create_enhanced_app
from .services.enhanced_mcp_client import create_mcp_client, EnhancedMCPClient


# Import enhanced components
# try:

#     HAS_ENHANCED = True
# except ImportError:
#     HAS_ENHANCED = False
#     create_enhanced_app = None
#     create_mcp_client = None
#     EnhancedMCPClient = None

# Use enhanced version by default if available
def create_flask_app():
    """Create Flask app - enhanced version if available, otherwise original."""
    # if HAS_ENHANCED:
    return create_enhanced_app()
    # else:
        # return create_original_app()

__all__ = [
    "create_flask_app", 
    "create_mcp_client",
    "EnhancedMCPClient"
]