"""
Flask-based MCP Client UI for Dynamic Client Registration.

This module provides a web interface for:
- Dynamic client registration across multiple OAuth providers
- Token acquisition and management
- Protected API calls to MCP server
- Client CRUD operations with JSON persistence
"""

import asyncio
import json
import logging
import httpx
from datetime import datetime, UTC
from typing import Dict, Any, Optional, List
from urllib.parse import urlencode

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort, session
from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, SelectField, SelectMultipleField, 
    SubmitField, validators
)
from wtforms.widgets import CheckboxInput, ListWidget
from wtforms.validators import DataRequired, Email

from src.shared.storage.json_store import JSONClientStore, ClientStorageError
from src.mcp_client.constants import PROVIDERS
from src.auth_server.models.client import (
    ClientRegistrationRequest,
    ClientRegistrationResponse,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod,
)

logger = logging.getLogger(__name__)


class MultiCheckboxField(SelectMultipleField):
    """Custom field that renders multiple checkboxes."""
    widget = ListWidget(prefix_label=False)
    option_widget = CheckboxInput()


class ClientRegistrationForm(FlaskForm):
    """Form for dynamic client registration."""
    
    provider = SelectField(
        'Authorization Server Provider',
        choices=[
            ('mock', 'Mock Server (Testing)'),
            ('keycloak', 'Keycloak'),
            ('okta', 'Okta')
        ],
        validators=[DataRequired()],
        default='mock'
    )
    
    client_name = StringField(
        'Client Name',
        validators=[DataRequired()],
        description='A human-readable name for the client application'
    )
    
    redirect_uris = TextAreaField(
        'Redirect URIs',
        validators=[DataRequired()],
        description='One redirect URI per line'
    )
    
    grant_types = MultiCheckboxField(
        'Grant Types',
        choices=[
            ('authorization_code', 'Authorization Code'),
            ('client_credentials', 'Client Credentials'),
            ('refresh_token', 'Refresh Token')
        ],
        default=['authorization_code']
    )
    
    response_types = MultiCheckboxField(
        'Response Types',
        choices=[
            ('code', 'Authorization Code'),
            ('token', 'Implicit Token')
        ],
        default=['code']
    )
    
    application_type = SelectField(
        'Application Type',
        choices=[
            ('web', 'Web Application'),
            ('native', 'Native Application')
        ],
        default='web'
    )
    
    token_endpoint_auth_method = SelectField(
        'Token Endpoint Authentication Method',
        choices=[
            ('client_secret_basic', 'Client Secret Basic'),
            ('client_secret_post', 'Client Secret Post'),
            ('none', 'None (Public Client)')
        ],
        default='client_secret_basic'
    )
    
    scope = StringField(
        'Requested Scopes',
        description='Space-separated list of OAuth scopes',
        default='flight:read flight:book'
    )
    
    submit = SubmitField('Register Client')


class TokenRequestForm(FlaskForm):
    """Form for requesting OAuth access tokens."""
    
    scopes = StringField(
        'Scopes',
        validators=[DataRequired()],
        description='Space-separated list of scopes to request',
        default='flight:read flight:book'
    )
    
    submit = SubmitField('Get Access Token')


class APICallForm(FlaskForm):
    """Form for making protected API calls."""
    
    endpoint = StringField(
        'API Endpoint',
        validators=[DataRequired()],
        description='Full URL or relative path to API endpoint',
        default='/api/flights/search'
    )
    
    method = SelectField(
        'HTTP Method',
        choices=[
            ('GET', 'GET'),
            ('POST', 'POST'),
            ('PUT', 'PUT'),
            ('DELETE', 'DELETE')
        ],
        default='GET'
    )
    
    data = TextAreaField(
        'Request Data (JSON)',
        description='JSON data for POST/PUT requests',
        default='{"origin": "NYC", "destination": "LAX", "departure_date": "2024-12-25"}'
    )
    
    submit = SubmitField('Make API Call')


class MCPClientService:
    """Service class for MCP client operations."""
    
    def __init__(self, client_db_path: str = "clients.json"):
        """
        Initialize MCP client service.
        
        Args:
            client_db_path: Path to JSON file for client persistence
        """
        self.client_store = JSONClientStore(client_db_path)
        self.provider_configs = PROVIDERS
    
    async def register_client_async(self, provider: str, request: ClientRegistrationRequest) -> ClientRegistrationResponse:
        """
        Register client with specified OAuth provider asynchronously.
        
        Args:
            provider: OAuth provider name
            request: Client registration request
            
        Returns:
            ClientRegistrationResponse: Registration response from provider
        """
        if provider not in self.provider_configs:
            raise ValueError(f"Unsupported provider: {provider}")
        
        config = self.provider_configs[provider]
        registration_endpoint = config['registration_endpoint']
        
        # Prepare registration request
        registration_data = {
            'redirect_uris': [str(uri) for uri in request.redirect_uris],
            'grant_types': [gt.value if hasattr(gt, 'value') else str(gt) for gt in request.grant_types],
            'response_types': [rt.value if hasattr(rt, 'value') else str(rt) for rt in request.response_types],
            'application_type': request.application_type.value if hasattr(request.application_type, 'value') else str(request.application_type) if request.application_type else 'web',
            'token_endpoint_auth_method': request.token_endpoint_auth_method.value if hasattr(request.token_endpoint_auth_method, 'value') else str(request.token_endpoint_auth_method) if request.token_endpoint_auth_method else 'client_secret_basic'
        }
        
        if request.client_name:
            registration_data['client_name'] = request.client_name
        if request.scope:
            registration_data['scope'] = request.scope
        
        logger.info(f"Registering client with {provider}: {registration_data}")
        
        # Make registration request
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    registration_endpoint,
                    json=registration_data,
                    headers={'Content-Type': 'application/json'},
                    timeout=30.0
                )
                response.raise_for_status()
                
                response_data = response.json()
                logger.info(f"Client registration successful: {response_data.get('client_id')}")
                
                # Create response object
                registration_response = ClientRegistrationResponse(
                    client_id=response_data['client_id'],
                    client_secret=response_data.get('client_secret'),
                    registration_access_token=response_data.get('registration_access_token'),
                    registration_client_uri=response_data.get('registration_client_uri'),
                    client_id_issued_at=datetime.fromisoformat(
                        response_data['client_id_issued_at'].replace('Z', '+00:00')
                    ) if response_data.get('client_id_issued_at') else datetime.now(UTC),
                    redirect_uris=response_data.get('redirect_uris', request.redirect_uris),
                    grant_types=[GrantType(gt) for gt in response_data.get('grant_types', [])],
                    response_types=[ResponseType(rt) for rt in response_data.get('response_types', [])],
                    application_type=ApplicationType(response_data.get('application_type', 'web')),
                    token_endpoint_auth_method=TokenEndpointAuthMethod(
                        response_data.get('token_endpoint_auth_method', 'client_secret_basic')
                    ),
                    client_name=response_data.get('client_name', request.client_name),
                    scope=response_data.get('scope', request.scope)
                )
                
                # Save client to database
                client_data = {
                    'client_id': registration_response.client_id,
                    'client_secret': registration_response.client_secret,
                    'client_name': registration_response.client_name,
                    'provider': provider,
                    'redirect_uris': [str(uri) for uri in registration_response.redirect_uris],
                    'grant_types': [gt.value if hasattr(gt, 'value') else str(gt) for gt in registration_response.grant_types],
                    'response_types': [rt.value if hasattr(rt, 'value') else str(rt) for rt in registration_response.response_types],
                    'application_type': registration_response.application_type.value if hasattr(registration_response.application_type, 'value') else str(registration_response.application_type),
                    'token_endpoint_auth_method': registration_response.token_endpoint_auth_method.value if hasattr(registration_response.token_endpoint_auth_method, 'value') else str(registration_response.token_endpoint_auth_method),
                    'scope': registration_response.scope,
                    'registration_access_token': registration_response.registration_access_token,
                    'registration_client_uri': registration_response.registration_client_uri,
                    'client_id_issued_at': registration_response.client_id_issued_at.isoformat(),
                    'status': 'active'
                }
                
                self.save_client_to_db(client_data)
                
                return registration_response
                
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error during registration: {e.response.status_code} - {e.response.text}")
                raise Exception(f"Registration failed: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                logger.error(f"Error during client registration: {e}")
                raise Exception(f"Registration failed: {str(e)}")
    
    async def get_access_token(self, client_id: str, client_secret: str, 
                              provider: str, scopes: List[str]) -> Dict[str, Any]:
        """
        Get OAuth access token using client credentials flow.
        
        Args:
            client_id: OAuth client ID
            client_secret: OAuth client secret
            provider: OAuth provider name
            scopes: List of requested scopes
            
        Returns:
            dict: Token response from provider
        """
        if provider not in self.provider_configs:
            raise ValueError(f"Unsupported provider: {provider}")
        
        config = self.provider_configs[provider]
        token_endpoint = config['token_endpoint']
        
        # Prepare token request
        token_data = {
            'grant_type': 'client_credentials',
            'scope': ' '.join(scopes)
        }
        
        logger.info(f"Requesting access token from {provider} for client {client_id}")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    token_endpoint,
                    data=token_data,
                    auth=(client_id, client_secret),
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    timeout=30.0
                )
                response.raise_for_status()
                
                token_response = response.json()
                logger.info(f"Access token acquired successfully for client {client_id}")
                
                # Update client with token information
                self.update_client_in_db(client_id, {
                    'access_token': token_response.get('access_token'),
                    'token_type': token_response.get('token_type'),
                    'expires_in': token_response.get('expires_in'),
                    'scope': token_response.get('scope'),
                    'token_acquired_at': datetime.now(UTC).isoformat()
                })
                
                return token_response
                
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error during token request: {e.response.status_code} - {e.response.text}")
                raise Exception(f"Token request failed: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                logger.error(f"Error during token request: {e}")
                raise Exception(f"Token request failed: {str(e)}")
    
    async def call_protected_api(self, endpoint: str, method: str, 
                                access_token: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make protected API call using OAuth access token.
        
        Args:
            endpoint: API endpoint URL
            method: HTTP method
            access_token: OAuth access token
            data: Optional request data (sent as query params for GET, body for POST/PUT)
            
        Returns:
            dict: API response
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        # Default to MCP server if relative URL
        if endpoint.startswith('/'):
            endpoint = f'http://localhost:8001{endpoint}'
        
        # Handle data based on HTTP method
        request_kwargs = {
            'method': method.upper(),
            'url': endpoint,
            'headers': headers,
            'timeout': 30.0
        }
        
        if data:
            if method.upper() == 'GET':
                # For GET requests, send data as query parameters
                # Also handle the date field mapping for flight search
                query_data = data.copy()
                if 'date' in query_data and 'departure_date' not in query_data:
                    query_data['departure_date'] = query_data.pop('date')
                request_kwargs['params'] = query_data
                logger.info(f"Sending GET request with query params: {query_data}")
            else:
                # For POST/PUT requests, send data as JSON body
                request_kwargs['json'] = data
                logger.info(f"Sending {method} request with JSON body: {data}")
        
        logger.info(f"Making {method} request to {endpoint}")
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.request(**request_kwargs)
                response.raise_for_status()
                
                api_response = response.json()
                logger.info(f"API call successful: {method} {endpoint}")
                
                return api_response
                
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error during API call: {e.response.status_code} - {e.response.text}")
                error_response = {
                    'error': f'HTTP {e.response.status_code}',
                    'message': e.response.text
                }
                return error_response
            except Exception as e:
                logger.error(f"Error during API call: {e}")
                return {'error': 'Request failed', 'message': str(e)}
    
    def save_client_to_db(self, client_data: Dict[str, Any]) -> None:
        """Save client data to JSON database."""
        try:
            self.client_store.create_client(client_data)
            logger.info(f"Client saved to database: {client_data['client_id']}")
        except ClientStorageError as e:
            logger.error(f"Failed to save client to database: {e}")
            raise
    
    def get_client_from_db(self, client_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve client data from JSON database."""
        return self.client_store.get_client(client_id)
    
    def update_client_in_db(self, client_id: str, updates: Dict[str, Any]) -> bool:
        """Update client data in JSON database."""
        return self.client_store.update_client(client_id, updates)
    
    def delete_client_from_db(self, client_id: str) -> bool:
        """Delete client from JSON database."""
        return self.client_store.delete_client(client_id)
    
    def list_all_clients(self) -> Dict[str, Any]:
        """List all clients from database."""
        clients = self.client_store.list_clients()
        return {client['client_id']: client for client in clients}
    
    def get_provider_configuration(self, provider: str) -> Dict[str, str]:
        """Get provider configuration."""
        return self.provider_configs.get(provider, {})


def create_flask_app(client_db_path: str = "clients.json") -> Flask:
    """
    Create and configure Flask application.
    
    Args:
        client_db_path: Path to JSON client database
        
    Returns:
        Flask: Configured Flask application
    """
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
    app.config['WTF_CSRF_ENABLED'] = True
    
    # Initialize MCP client service
    mcp_service = MCPClientService(client_db_path)
    
    @app.route('/')
    def index():
        """Main index page."""
        clients = mcp_service.list_all_clients()
        return render_template('index.html', clients=clients)
    
    @app.route('/register', methods=['GET', 'POST'])
    def register_client():
        """Client registration page."""
        form = ClientRegistrationForm()
        
        if form.validate_on_submit():
            try:
                # Parse form data
                redirect_uris = [uri.strip() for uri in form.redirect_uris.data.split('\n') if uri.strip()]
                grant_types = [GrantType(gt) for gt in form.grant_types.data]
                response_types = [ResponseType(rt) for rt in form.response_types.data]
                
                # Create registration request
                registration_request = ClientRegistrationRequest(
                    redirect_uris=redirect_uris,
                    grant_types=grant_types,
                    response_types=response_types,
                    application_type=ApplicationType(form.application_type.data),
                    token_endpoint_auth_method=TokenEndpointAuthMethod(form.token_endpoint_auth_method.data),
                    client_name=form.client_name.data,
                    scope=form.scope.data
                )
                
                # Register client asynchronously
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    registration_response = loop.run_until_complete(
                        mcp_service.register_client_async(form.provider.data, registration_request)
                    )
                finally:
                    loop.close()
                
                flash(f'Client registered successfully! Client ID: {registration_response.client_id}', 'success')
                return redirect(url_for('client_details', client_id=registration_response.client_id))
                
            except Exception as e:
                logger.error(f"Client registration failed: {e}")
                flash(f'Registration failed: {str(e)}', 'error')
        
        return render_template('register.html', form=form)
    
    @app.route('/clients')
    def client_list():
        """List all registered clients."""
        clients = mcp_service.list_all_clients()
        return render_template('client_list.html', clients=clients)
    
    @app.route('/clients/<client_id>')
    def client_details(client_id: str):
        """Show client details."""
        client = mcp_service.get_client_from_db(client_id)
        if not client:
            abort(404)
        
        # Get token from session if available
        token_data = session.get(f'access_token_{client_id}')
        
        return render_template('client_details.html', 
                             client=client, 
                             client_id=client_id,
                             token_data=token_data)
    
    @app.route('/clients/<client_id>/token', methods=['POST'])
    def request_token(client_id: str):
        """Request access token for client."""
        client = mcp_service.get_client_from_db(client_id)
        if not client:
            abort(404)
        
        grant_type = request.form.get('grant_type')
        scope = request.form.get('scope')
        
        try:
            scopes = scope.split() if scope else ['flight:read', 'flight:book']
            
            # Get access token asynchronously
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                token_response = loop.run_until_complete(
                    mcp_service.get_access_token(
                        client['client_id'],
                        client['client_secret'],
                        client['provider'],
                        scopes
                    )
                )
                
                # Store the token in session for display
                session[f'access_token_{client_id}'] = {
                    'token': token_response.get('access_token'),
                    'token_type': token_response.get('token_type', 'Bearer'),
                    'expires_in': token_response.get('expires_in'),
                    'scope': token_response.get('scope')
                }
                
            finally:
                loop.close()
            
            flash(f'Access token acquired successfully!', 'success')
            
        except Exception as e:
            logger.error(f"Token request failed: {e}")
            flash(f'Token request failed: {str(e)}', 'error')
        
        return redirect(url_for('client_details', client_id=client_id))
    
    @app.route('/clients/<client_id>/test-api', methods=['POST'])
    def test_api(client_id: str):
        """Test API call with provided token."""
        client = mcp_service.get_client_from_db(client_id)
        if not client:
            abort(404)
        
        access_token = request.form.get('access_token')
        endpoint = request.form.get('endpoint')
        method = request.form.get('method', 'GET')
        payload = request.form.get('payload')
        
        if not access_token:
            flash('Access token is required', 'error')
            return redirect(url_for('client_details', client_id=client_id))
        
        try:
            # Parse request data
            request_data = None
            if payload and payload.strip():
                try:
                    request_data = json.loads(payload)
                except json.JSONDecodeError:
                    flash('Invalid JSON payload', 'error')
                    return redirect(url_for('client_details', client_id=client_id))
            
            # Make API call asynchronously
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                api_response = loop.run_until_complete(
                    mcp_service.call_protected_api(
                        endpoint,
                        method,
                        access_token,
                        request_data
                    )
                )
            finally:
                loop.close()
            
            # Store full response in session and format response for user
            if 'error' in api_response:
                flash(f'API Error: {api_response.get("message", "Unknown error")}', 'error')
                session.pop('last_api_response', None)  # Clear any previous response
            else:
                # Store the full response in session for display
                session['last_api_response'] = {
                    'endpoint': endpoint,
                    'method': method,
                    'timestamp': datetime.now(UTC).isoformat(),
                    'response': api_response
                }
                flash(f'API call successful! Check the API Response section below for full details.', 'success')
            
        except Exception as e:
            logger.error(f"API call failed: {e}")
            flash(f'API call failed: {str(e)}', 'error')
        
        return redirect(url_for('client_details', client_id=client_id))
    
    @app.route('/clients/<client_id>/delete', methods=['POST'])
    def delete_client(client_id: str):
        """Delete client."""
        try:
            success = mcp_service.delete_client_from_db(client_id)
            if success:
                flash('Client deleted successfully!', 'success')
            else:
                flash('Client not found', 'error')
        except Exception as e:
            logger.error(f"Client deletion failed: {e}")
            flash(f'Client deletion failed: {str(e)}', 'error')
        
        return redirect(url_for('client_list'))
    
    return app


if __name__ == '__main__':
    # Create and run Flask app
    app = create_flask_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
