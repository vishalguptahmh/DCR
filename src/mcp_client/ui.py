"""
Flask UI for MCP Client registration interface.

This module provides a simple web interface for users to register
their applications with the MCP system.
"""

from flask import Flask, render_template, request, jsonify, session
import requests
from typing import Dict, Any, Optional
import os

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-key-change-in-production')

# Configuration for the API server
API_SERVER_URL = os.environ.get('API_SERVER_URL', 'http://localhost:8000')


@app.route('/')
def index():
    """
    Main page for client registration.
    """
    return render_template('index.html')


@app.route('/register', methods=['POST'])
def register_client():
    """
    Handle client registration form submission.
    """
    try:
        # Get form data
        client_name = request.form.get('client_name')
        redirect_uris = request.form.get('redirect_uris', '').split('\n')
        scopes = request.form.get('scopes', '').split()
        
        # Prepare registration request
        registration_data = {
            'client_name': client_name,
            'redirect_uris': [uri.strip() for uri in redirect_uris if uri.strip()],
            'grant_types': ['authorization_code', 'refresh_token'],
            'response_types': ['code'],
            'scope': ' '.join(scopes) if scopes else 'openid profile'
        }
        
        # Call the API server
        response = requests.post(
            f"{API_SERVER_URL}/register",
            json=registration_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 201:
            client_data = response.json()
            # Store in session for display
            session['client_data'] = client_data
            return jsonify({
                'status': 'success',
                'message': 'Client registered successfully',
                'client_id': client_data.get('client_id'),
                'redirect_url': '/client-details'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': f'Registration failed: {response.text}'
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Registration failed: {str(e)}'
        }), 500


@app.route('/client-details')
def client_details():
    """
    Display registered client details.
    """
    client_data = session.get('client_data')
    if not client_data:
        return render_template('error.html', 
                             message='No client data found. Please register first.')
    
    return render_template('client_details.html', client=client_data)


@app.route('/health')
def health():
    """
    Health check endpoint.
    """
    return jsonify({'status': 'healthy'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)
