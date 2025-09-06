"""
API Server Module

FastAPI-based Dynamic Client Registration server implementing RFC 7591.
Provides OAuth 2.1 client registration, management, and introspection endpoints.
"""

from .routes import router as api_router

__all__ = ["api_router"]
