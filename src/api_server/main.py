"""
FastAPI application for Dynamic Client Registration.

This module provides the main FastAPI application with all routes
and middleware configured for the DCR service.
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
import logging

from src.api_server.routes import router
from src.auth_server.base import (
    ClientRegistrationError,
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)

# Configure logging with debug level for comprehensive output
logging.basicConfig(
    level=logging.DEBUG,  # Changed to DEBUG for detailed logging
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),  # Console output
    ]
)

# Set specific loggers to appropriate levels
logging.getLogger("uvicorn").setLevel(logging.INFO)
logging.getLogger("uvicorn.access").setLevel(logging.INFO)
logging.getLogger("fastapi").setLevel(logging.INFO)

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

# Add content-type validation middleware
@app.middleware("http")
async def validate_content_type(request: Request, call_next):
    """Validate content type for POST requests."""
    if request.method == "POST" and request.url.path == "/register":
        content_type = request.headers.get("content-type", "").lower()
        if content_type and not content_type.startswith("application/json"):
            return JSONResponse(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                content={
                    "error": "invalid_request",
                    "error_description": "Unsupported content type. Content-Type must be application/json"
                }
            )
    return await call_next(request)

# Add request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming HTTP requests and responses."""
    import time
    
    start_time = time.time()
    
    # Log incoming request
    logger.info(f"🌐 === INCOMING REQUEST ===")
    logger.info(f"Method: {request.method}")
    logger.info(f"URL: {request.url}")
    logger.info(f"Headers: {dict(request.headers)}")
    
    # Read and log request body for POST/PUT requests
    if request.method in ["POST", "PUT", "PATCH"]:
        body = await request.body()
        if body:
            try:
                import json
                body_str = body.decode('utf-8')
                logger.info(f"Request Body: {body_str}")
                
                # Restore the body for the actual handler
                async def receive():
                    return {"type": "http.request", "body": body}
                request._receive = receive
            except Exception as e:
                logger.debug(f"Could not decode request body: {e}")
    
    logger.info(f"🌐 === REQUEST PROCESSING START ===")
    
    # Process the request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(f"🌐 === RESPONSE ===")
    logger.info(f"Status Code: {response.status_code}")
    logger.info(f"Processing Time: {process_time:.4f} seconds")
    logger.info(f"Response Headers: {dict(response.headers)}")
    logger.info(f"🌐 === REQUEST COMPLETED ===")
    
    return response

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
    
    # Determine error description based on error type
    error_description = "Request validation failed"
    errors = exc.errors()
    
    if errors:
        first_error = errors[0]
        error_type = first_error.get('type', '')
        
        if error_type == 'json_invalid':
            error_description = "Invalid JSON format"
        elif error_type == 'url_parsing':
            error_description = "Invalid URL format"
        elif 'missing' in error_type:
            error_description = "Required field missing"
        elif 'type_error' in error_type:
            error_description = "Invalid field type"
    
    # Sanitize error details to ensure JSON serializability
    sanitized_errors = []
    for error in exc.errors():
        sanitized_error = error.copy()
        if 'input' in sanitized_error and isinstance(sanitized_error['input'], bytes):
            # Replace bytes with a description
            sanitized_error['input'] = f"<bytes: {len(sanitized_error['input'])} bytes>"
        sanitized_errors.append(sanitized_error)
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "invalid_request",
            "error_description": error_description,
            "detail": sanitized_errors
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions like 405 Method Not Allowed and 404 Not Found."""
    if exc.status_code == 405:
        return JSONResponse(
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
            content={
                "error": "invalid_request",
                "error_description": "Method not allowed for this endpoint"
            }
        )
    elif exc.status_code == 404:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "invalid_request",
                "error_description": "Route not found"
            }
        )
    
    # For other HTTP exceptions, return the default error format
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "invalid_request",
            "error_description": exc.detail if hasattr(exc, 'detail') else str(exc)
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
