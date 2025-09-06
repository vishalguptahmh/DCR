"""
FastAPI routes for Dynamic Client Registration endpoints.

This module implements the REST API endpoints following RFC 7591
specifications for Dynamic Client Registration.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

from src.dcr.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    ClientUpdateRequest,
)
from src.dcr.client.registration import ClientRegistrationService
from src.dcr.providers.base import (
    InvalidRequestError,
    InvalidClientError,
    ClientNotFoundError,
)
from src.dcr.config import get_settings
from src.dcr.dependencies import get_registration_service

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Security scheme for Bearer tokens
security = HTTPBearer(auto_error=False)


def extract_bearer_token(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """
    Extract bearer token from Authorization header.
    
    Args:
        authorization: Authorization header value
        
    Returns:
        str: Bearer token if present, None otherwise
    """
    if not authorization:
        return None
    
    if not authorization.startswith("Bearer "):
        return None
    
    return authorization[7:]  # Remove "Bearer " prefix


@router.post("/register", response_model=ClientRegistrationResponse, status_code=status.HTTP_201_CREATED, tags=["Client Registration"])
async def register_client(
    request: ClientRegistrationRequest,
    service: ClientRegistrationService = Depends(get_registration_service),
    initial_access_token: Optional[str] = Depends(extract_bearer_token)
):
    """
    Register a new OAuth 2.1/OIDC client.
    
    This endpoint implements RFC 7591 Dynamic Client Registration.
    
    Args:
        request: Client registration request data
        service: Registration service dependency
        initial_access_token: Optional initial access token from Authorization header
        
    Returns:
        ClientRegistrationResponse: Registered client information
        
    Raises:
        HTTPException: Various HTTP errors based on the registration result
    """
    logger.info(f"=== CLIENT REGISTRATION REQUEST START ===")
    logger.info(f"Request payload: {request.model_dump_json(indent=2)}")
    logger.info(f"Initial access token: {'***PRESENT***' if initial_access_token else 'None'}")
    logger.info(f"Registering new client: {request.client_name}")
    
    # Add initial access token to request if provided
    if initial_access_token:
        request.initial_access_token = initial_access_token
        logger.debug(f"Added initial access token to request")
    
    try:
        logger.debug(f"Calling registration service...")
        response = await service.register_client(request)
        
        logger.info(f"Successfully registered client: {response.client_id}")
        logger.info(f"Response payload: {response.model_dump_json(indent=2)}")
        logger.info(f"=== CLIENT REGISTRATION REQUEST END (SUCCESS) ===")
        return response
        
    except InvalidRequestError as e:
        logger.warning(f"Invalid registration request: {e.message}")
        logger.info(f"=== CLIENT REGISTRATION REQUEST END (INVALID REQUEST) ===")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )


@router.get("/clients/{client_id}", response_model=ClientRegistrationResponse, tags=["Client Management"])
async def get_client(
    client_id: str,
    service: ClientRegistrationService = Depends(get_registration_service),
    registration_access_token: Optional[str] = Depends(extract_bearer_token)
):
    """
    Retrieve client configuration.
    
    This endpoint requires the registration access token provided during
    client registration.
    
    Args:
        client_id: Client identifier
        service: Registration service dependency
        registration_access_token: Registration access token from Authorization header
        
    Returns:
        ClientRegistrationResponse: Current client configuration
        
    Raises:
        HTTPException: Various HTTP errors based on the retrieval result
    """
    logger.info(f"=== CLIENT RETRIEVAL REQUEST START ===")
    logger.info(f"Client ID: {client_id}")
    logger.info(f"Registration access token: {'***PRESENT***' if registration_access_token else 'None'}")
    
    if not registration_access_token:
        logger.warning(f"Missing authorization token for client retrieval: {client_id}")
        logger.info(f"=== CLIENT RETRIEVAL REQUEST END (MISSING TOKEN) ===")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "invalid_client",
                "error_description": "Authorization header required"
            }
        )
    
    try:
        logger.debug(f"Calling service to retrieve client: {client_id}")
        response = await service.get_client(client_id, registration_access_token)
        
        logger.info(f"Successfully retrieved client: {client_id}")
        logger.info(f"Response payload: {response.model_dump_json(indent=2)}")
        logger.info(f"=== CLIENT RETRIEVAL REQUEST END (SUCCESS) ===")
        return response
        
    except ClientNotFoundError as e:
        logger.warning(f"Client not found: {client_id}")
        logger.info(f"=== CLIENT RETRIEVAL REQUEST END (NOT FOUND) ===")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )
    except InvalidClientError as e:
        logger.warning(f"Invalid client credentials: {client_id}")
        logger.info(f"=== CLIENT RETRIEVAL REQUEST END (INVALID CREDENTIALS) ===")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )


@router.put("/clients/{client_id}", response_model=ClientRegistrationResponse, tags=["Client Management"])
async def update_client(
    client_id: str,
    update_request: ClientUpdateRequest,
    service: ClientRegistrationService = Depends(get_registration_service),
    registration_access_token: Optional[str] = Depends(extract_bearer_token)
):
    """
    Update client configuration.
    
    This endpoint allows partial updates of client metadata using the
    registration access token.
    
    Args:
        client_id: Client identifier
        update_request: Fields to update
        service: Registration service dependency
        registration_access_token: Registration access token from Authorization header
        
    Returns:
        ClientRegistrationResponse: Updated client configuration
        
    Raises:
        HTTPException: Various HTTP errors based on the update result
    """
    logger.info(f"Updating client: {client_id}")
    
    if not registration_access_token:
        logger.warning(f"Missing authorization token for client update: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "invalid_client",
                "error_description": "Authorization header required"
            }
        )
    
    try:
        response = await service.update_client(client_id, registration_access_token, update_request)
        logger.info(f"Successfully updated client: {client_id}")
        return response
        
    except ClientNotFoundError as e:
        logger.warning(f"Client not found for update: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )
    except InvalidClientError as e:
        logger.warning(f"Invalid client credentials for update: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )
    except InvalidRequestError as e:
        logger.warning(f"Invalid update request for client {client_id}: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )


@router.delete("/clients/{client_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Client Management"])
async def delete_client(
    client_id: str,
    service: ClientRegistrationService = Depends(get_registration_service),
    registration_access_token: Optional[str] = Depends(extract_bearer_token)
):
    """
    Delete client registration.
    
    This endpoint permanently removes the client registration using the
    registration access token.
    
    Args:
        client_id: Client identifier
        service: Registration service dependency
        registration_access_token: Registration access token from Authorization header
        
    Raises:
        HTTPException: Various HTTP errors based on the deletion result
    """
    logger.info(f"Deleting client: {client_id}")
    
    if not registration_access_token:
        logger.warning(f"Missing authorization token for client deletion: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "invalid_client",
                "error_description": "Authorization header required"
            }
        )
    
    try:
        await service.delete_client(client_id, registration_access_token)
        logger.info(f"Successfully deleted client: {client_id}")
        # Return 204 No Content - no response body
        
    except ClientNotFoundError as e:
        logger.warning(f"Client not found for deletion: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )
    except InvalidClientError as e:
        logger.warning(f"Invalid client credentials for deletion: {client_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": e.error_code,
                "error_description": e.message
            }
        )
