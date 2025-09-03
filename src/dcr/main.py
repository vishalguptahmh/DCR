"""
FastAPI application for Dynamic Client Registration.

This module provides the main FastAPI application with all routes
and middleware configured for the DCR service.
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

from src.dcr.api.routes import router
from src.dcr.providers.base import (
    ClientRegistrationError,
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Dynamic Client Registration API",
    description="RFC 7591 compliant Dynamic Client Registration service supporting OAuth 2.1 and OpenID Connect",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)


# Exception handlers
@app.exception_handler(InvalidRequestError)
async def invalid_request_handler(request: Request, exc: InvalidRequestError):
    """Handle invalid request errors."""
    logger.warning(f"Invalid request: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": exc.error_code,
            "error_description": exc.message
        }
    )


@app.exception_handler(InvalidClientError)
async def invalid_client_handler(request: Request, exc: InvalidClientError):
    """Handle invalid client errors."""
    logger.warning(f"Invalid client: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": exc.error_code,
            "error_description": exc.message
        }
    )


@app.exception_handler(ClientNotFoundError)
async def client_not_found_handler(request: Request, exc: ClientNotFoundError):
    """Handle client not found errors."""
    logger.warning(f"Client not found: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": exc.error_code,
            "error_description": exc.message
        }
    )


@app.exception_handler(ClientRegistrationError)
async def client_registration_error_handler(request: Request, exc: ClientRegistrationError):
    """Handle general client registration errors."""
    logger.error(f"Client registration error: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": exc.error_code,
            "error_description": exc.message
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "invalid_request",
            "error_description": "Request validation failed",
            "detail": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "server_error",
            "error_description": "An unexpected error occurred"
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        dict: Health status information
    """
    return {
        "status": "healthy",
        "service": "dynamic-client-registration",
        "version": "0.1.0"
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint providing API information.
    
    Returns:
        dict: API information and links
    """
    return {
        "service": "Dynamic Client Registration API",
        "version": "0.1.0",
        "description": "RFC 7591 compliant Dynamic Client Registration service",
        "docs_url": "/docs",
        "openapi_url": "/openapi.json",
        "endpoints": {
            "register": "POST /register",
            "get_client": "GET /clients/{client_id}",
            "update_client": "PUT /clients/{client_id}",
            "delete_client": "DELETE /clients/{client_id}",
            "health": "GET /health"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.dcr.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
