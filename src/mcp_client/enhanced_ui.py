"""
Enhanced MCP Client UI with support for both registration flows.

This module provides a comprehensive web interface for:
1. Provider selection (Mock, Keycloak, Okta)
2. Flow selection (Direct Registration vs Discovery Flow)
3. Dynamic client registration with full logging
4. Token management and API testing
5. Real-time flow monitoring
"""

import asyncio
import json
import logging
from datetime import datetime, UTC
from typing import Dict, Any, Optional, List
from urllib.parse import urlencode

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort, session
from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, SelectField, SelectMultipleField, 
    SubmitField, validators, RadioField, BooleanField
)
from wtforms.widgets import CheckboxInput, ListWidget
from wtforms.validators import DataRequired, Email, Optional as OptionalValidator

from src.shared.storage.json_store import JSONClientStore, ClientStorageError
from src.mcp_client.services.enhanced_mcp_client import (
    create_mcp_client,
    EnhancedMCPClient,
    RegistrationFlow,
    MCPFlowConfig,
    RegistrationError,
    TokenError,
    APIError
)
from src.shared.logging_utils import mcp_client_logger


class EnhancedClientRegistrationForm(FlaskForm):
    """Enhanced form for MCP client registration with flow selection."""
    
    # Provider selection
    # add urls in PROVIDER_AUTH_SERVER_URLS in unified server contants
    provider = SelectField(
        'Authorization Server Provider',
        choices=[
            ('mock', 'Mock Server (Testing) - localhost:8002'),
            ('keycloak', 'Keycloak - localhost:8080'),
            ('identity', 'Identity - Custom Configuration'),
            ('okta', 'Okta - Custom Configuration')
        ],
        validators=[DataRequired()],
        default='mock',
        description='Choose your OAuth 2.1 identity provider'
    )
    
    # Flow selection
    flow_type = RadioField(
        'Registration Flow Type',
        choices=[
            ('discovery', 'MCP Discovery Flow (Recommended) - Start with protected resource URL'),
            ('direct', 'Direct Registration - Use known endpoints directly')
        ],
        validators=[DataRequired()],
        default='discovery',
        description='Choose how to discover and register with the authorization server'
    )
    
    # Client information
    client_name = StringField(
        'Client Name',
        validators=[DataRequired()],
        default='MCP Client',
        description='Human-readable name for your client application'
    )
    
    # Discovery flow fields
    resource_url = StringField(
        'Protected Resource URL',
        validators=[OptionalValidator()],
        default="http://localhost:8001/api/flights/search",
        description='URL to trigger MCP discovery (required for discovery flow)'
    )
    
    # Direct flow fields
    registration_endpoint = StringField(
        'Registration Endpoint',
        validators=[OptionalValidator()],
        description='Direct client registration endpoint (required for direct flow)'
    )
    
    token_endpoint = StringField(
        'Token Endpoint',
        validators=[OptionalValidator()],
        description='OAuth token endpoint (required for direct flow)'
    )
    
    # Common fields
    redirect_uris = TextAreaField(
        'Redirect URIs',
        validators=[DataRequired()],
        default='http://localhost:5001/callback',
        description='One redirect URI per line'
    )
    
    scopes = TextAreaField(
        'Requested Scopes',
        validators=[DataRequired()],
        default='flight:read flight:book',
        description='Space-separated list of OAuth scopes'
    )
    
    # Advanced options
    enable_logging = BooleanField(
        'Enable Detailed Logging',
        default=True,
        description='Log all HTTP requests and responses for debugging'
    )
    
    submit = SubmitField('Register Client')
    
    def validate(self, extra_validators=None):
        """Custom validation based on flow type."""
        if not super().validate(extra_validators):
            return False
        
        if self.flow_type.data == 'discovery':
            if not self.resource_url.data:
                self.resource_url.errors.append('Resource URL is required for discovery flow')
                return False
        elif self.flow_type.data == 'direct':
            if not self.registration_endpoint.data:
                self.registration_endpoint.errors.append('Registration endpoint is required for direct flow')
                return False
        
        return True


class APITestForm(FlaskForm):
    """Form for testing API calls with registered client."""
    
    method = SelectField(
        'HTTP Method',
        choices=[
            ('GET', 'GET'),
            ('POST', 'POST'),
            ('PUT', 'PUT'),
            ('DELETE', 'DELETE')
        ],
        validators=[DataRequired()],
        default='GET'
    )
    
    url = StringField(
        'API URL',
        validators=[DataRequired()],
        default='http://localhost:8001/api/flights/search',
        description='URL of the API endpoint to test'
    )
    
    body = TextAreaField(
        'Request Body (JSON)',
        description='JSON body for POST/PUT requests'
    )
    
    submit = SubmitField('Call API')


def create_enhanced_flask_app():
    """Create and configure the enhanced Flask application."""
    app = Flask(__name__)
    app.secret_key = 'enhanced-mcp-client-secret-key-change-in-production'
    
    # Initialize storage
    client_store = JSONClientStore('clients.json')
    
    @app.route('/')
    def index():
        """Enhanced home page with flow explanation."""
        return render_template('enhanced_index.html')
    
    @app.route('/register', methods=['GET', 'POST'])
    def register_client():
        """Enhanced client registration with flow selection."""
        form = EnhancedClientRegistrationForm()
        
        if form.validate_on_submit():
            try:
                # Prepare configuration
                flow_type = RegistrationFlow.DISCOVERY if form.flow_type.data == 'discovery' else RegistrationFlow.DIRECT
                scopes = form.scopes.data.split()
                redirect_uris = [uri.strip() for uri in form.redirect_uris.data.split('\n') if uri.strip()]
                
                # Create client configuration
                if flow_type == RegistrationFlow.DISCOVERY:
                    client = create_mcp_client(
                        provider=form.provider.data,
                        resource_url=form.resource_url.data,
                        client_name=form.client_name.data,
                        scopes=scopes
                    )
                else:
                    client = create_mcp_client(
                        provider=form.provider.data,
                        registration_endpoint=form.registration_endpoint.data,
                        token_endpoint=form.token_endpoint.data,
                        client_name=form.client_name.data,
                        scopes=scopes
                    )
                
                count = 0
                index = 0
                for item in  form.provider.choices:
                    if form.provider.data == item[0]:
                        index = count
                        print(f"index : {index}")
                        break
                    count = count + 1
                # Store client configuration for async processing
                session['pending_registration'] = {
                    'flow_type': form.flow_type.data,
                    'provider': form.provider.data,
                    'client_name': form.client_name.data,
                    'resource_url': form.resource_url.data,
                    'registration_endpoint': form.registration_endpoint.data,
                    'token_endpoint': form.token_endpoint.data,
                    'scopes': scopes,
                    'redirect_uris': redirect_uris,
                    'enable_logging': form.enable_logging.data,
                    'provider_index':index
                }
                
                flash('Registration configuration saved. Processing...', 'info')
                return redirect(url_for('process_registration'))
                
            except Exception as e:
                mcp_client_logger.log_error(e, "Registration Form Processing")
                flash(f'Error: {str(e)}', 'error')
        
        return render_template('enhanced_register.html', form=form)
    
    @app.route('/process_registration')
    def process_registration():
        """Process the registration asynchronously."""
        if 'pending_registration' not in session:
            flash('No pending registration found', 'error')
            return redirect(url_for('register_client'))
        
        return render_template('processing_registration.html')
    
    @app.route('/api/register_async', methods=['POST'])
    def register_async():
        """Async endpoint for processing registration."""
        if 'pending_registration' not in session:
            return jsonify({'error': 'No pending registration'}), 400
        
        config = session['pending_registration']
        
        try:
            # Run registration in thread pool to avoid blocking
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                result = loop.run_until_complete(_perform_registration(config))
                
                # Store successful registration
                client_store.create_client(result)
                
                # Clear pending registration
                session.pop('pending_registration', None)
                session['last_registration'] = result
                
                return jsonify({
                    'success': True,
                    'client_id': result['client_id'],
                    'message': 'Client registered successfully!'
                })
                
            finally:
                loop.close()
                
        except Exception as e:
            mcp_client_logger.log_error(e, "Async Registration")
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/clients')
    def list_clients():
        """List all registered clients."""
        try:
            clients = client_store.list_clients()
            return render_template('enhanced_client_list.html', clients=clients)
        except ClientStorageError as e:
            flash(f'Error loading clients: {str(e)}', 'error')
            return render_template('enhanced_client_list.html', clients=[])
    
    @app.route('/client/<client_id>')
    def client_details(client_id: str):
        """Show client details and test interface."""
        try:
            client_data = client_store.get_client(client_id)
            if not client_data:
                abort(404)
            
            test_form = APITestForm()
            return render_template('enhanced_client_details.html', 
                                 client_data=client_data, 
                                 test_form=test_form)
        except ClientStorageError as e:
            flash(f'Error loading client: {str(e)}', 'error')
            abort(404)
    
    @app.route('/client/<client_id>/test_api', methods=['POST'])
    def test_api(client_id: str):
        """Test API call with client credentials."""
        try:
            client_data = client_store.get_client(client_id)
            if not client_data:
                return jsonify({'error': 'Client not found'}), 404
            
            form = APITestForm()
            if not form.validate_on_submit():
                return jsonify({'error': 'Invalid form data'}), 400
            
            # Run API test in thread pool
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                result = loop.run_until_complete(_test_api_call(client_data, form))
                return jsonify(result)
            finally:
                loop.close()
                
        except Exception as e:
            mcp_client_logger.log_error(e, f"API Test for client {client_id}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/logs')
    def view_logs():
        """View recent log entries."""
        # For demo purposes, return recent log messages
        # In production, you might read from actual log files
        return render_template('logs.html')
    
    return app


async def _perform_registration(config: Dict[str, Any]) -> Dict[str, Any]:
    """Perform the actual client registration."""
    mcp_client_logger.log_flow_step("Starting Registration", config)
    provider=config['provider']
    client_name=config['client_name']
    scopes=config['scopes']
    additional={"provider_index":config['provider_index']}
    # Create client based on flow type
    if config['flow_type'] == 'discovery':
        client = create_mcp_client(
            provider=provider,
            resource_url=config['resource_url'],
            client_name=client_name,
            scopes=scopes,
            additional= additional
        )
    else:
        client = create_mcp_client(
            provider=provider,
            registration_endpoint=config['registration_endpoint'],
            token_endpoint=config['token_endpoint'],
            client_name=client_name,
            scopes=scopes,
            additional= additional
        )
    
    try:
        # Register client
        credentials = await client.register_client()
        
        # Get initial token
        token = await client.get_access_token()
        
        # Return complete registration data
        return {
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'client_name': credentials.client_name,
            'grant_types': credentials.grant_types,
            'scopes': credentials.scopes,
            'registration_access_token': credentials.registration_access_token,
            'registration_client_uri': credentials.registration_client_uri,
            'access_token': token.access_token,
            'token_type': token.token_type,
            'expires_in': token.expires_in,
            'provider': config['provider'],
            'flow_type': config['flow_type'],
            'registered_at': datetime.now(UTC).isoformat(),
            'discovery_result': client.discovery_result.__dict__ if client.discovery_result else None
        }
        
    finally:
        await client.close()


async def _test_api_call(client_data: Dict[str, Any], form: APITestForm) -> Dict[str, Any]:
    """Test an API call with stored client credentials."""
    mcp_client_logger.log_flow_step("Starting API Test", {
        'client_id': client_data['client_id'],
        'method': form.method.data,
        'url': form.url.data
    })
    
    # Recreate client from stored data
    if client_data['flow_type'] == 'discovery':
        client = create_mcp_client(
            provider=client_data['provider'],
            resource_url=client_data.get('resource_url', 'http://localhost:8001/api/flights/search'),
            client_name=client_data['client_name'],
            scopes=client_data['scopes']
        )
    else:
        client = create_mcp_client(
            provider=client_data['provider'],
            registration_endpoint=client_data.get('registration_endpoint'),
            token_endpoint=client_data.get('token_endpoint'),
            client_name=client_data['client_name'],
            scopes=client_data['scopes']
        )
    
    # Restore credentials
    from src.mcp_client.services.enhanced_mcp_client import MCPClientCredentials, MCPAccessToken
    
    client.client_credentials = MCPClientCredentials(
        client_id=client_data['client_id'],
        client_secret=client_data['client_secret'],
        client_name=client_data['client_name'],
        grant_types=client_data['grant_types'],
        scopes=client_data['scopes']
    )
    client.access_token = MCPAccessToken(
            access_token=client_data.get("access_token"),
            token_type=client_data.get("token_type", "Bearer"),
            expires_in=client_data.get("expires_in"),
            scope=client_data.get("scope"),
            refresh_token=client_data.get("refresh_token")
    )
    
    try:
        # Prepare request kwargs
        kwargs = {}
        if form.body.data:
            try:
                kwargs['json'] = json.loads(form.body.data)
            except json.JSONDecodeError:
                return {'error': 'Invalid JSON in request body'}
        
        # Make API call
        response = await client.call_api(form.method.data, form.url.data, **kwargs)
        
        # Parse response
        try:
            response_data = response.json()
        except:
            response_data = response.text
        
        return {
            'success': True,
            'status_code': response.status_code,
            'headers': dict(response.headers),
            'data': response_data
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
    finally:
        await client.close()


# For backwards compatibility
def create_flask_app():
    """Create the Flask application (backwards compatibility)."""
    return create_enhanced_flask_app()
