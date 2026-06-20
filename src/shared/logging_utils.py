"""
Comprehensive logging utilities for MCP DCR system.

Provides structured logging for all HTTP interactions, including
headers, request/response bodies, and error conditions.
"""

import logging
import json
import traceback
from typing import Dict, Any, Optional
from datetime import datetime, UTC


class MCPLogger:
    """Enhanced logger for MCP operations with detailed HTTP tracing."""
    
    def __init__(self, component_name: str):
        self.component = component_name
        self.logger = logging.getLogger(f"MCP.{component_name}")
        
        # Ensure logger is configured
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def log_http_request(self, method: str, url: str, headers: Dict[str, str] = None, 
                        body: Any = None, description: str = ""):
        """Log outgoing HTTP request with full details."""
        timestamp = datetime.now(UTC).isoformat()
        
        msg = f"\n{'='*60}\n"
        msg += f"-------📤 OUTGOING REQUEST - {self.component} - {description}------\n"
        msg += f"Timestamp: {timestamp}\n"
        msg += f"Method: {method} "
        msg += f"URL: {url}\n"
        
        if headers:
            msg += "Headers:\n"
            for key, value in headers.items():
                # Mask sensitive headers
                if key.lower() in ['authorization', 'client-secret', 'api-key']:
                    value = f"{value[:8]}..." if len(value) > 8 else "***"
                msg += f"  {key}: {value}\n"
        
        if body:
            msg += "Body:\n"
            if isinstance(body, dict):
                msg += json.dumps(body, indent=2)
            else:
                msg += str(body)
        
        msg += f"\n{'='*60}"
        self.logger.info(msg)
    
    def log_http_response(self, status_code: int, headers: Dict[str, str] = None,
                         body: Any = None, description: str = ""):
        """Log incoming HTTP response with full details."""
        timestamp = datetime.now(UTC).isoformat()
        
        level = "ERROR" if status_code >= 400 else "INFO"
        msg = f"\n{'='*60}\n"
        msg += f"--------📥 INCOMING RESPONSE - {self.component} - {description}-------\n"
        msg += f"Timestamp: {timestamp}\n"
        msg += f"Status: {status_code}\n"
        
        if headers:
            msg += "Headers:\n"
            for key, value in headers.items():
                msg += f"  {key}: {value}\n"
        
        if body:
            msg += "Body:\n"
            if isinstance(body, dict):
                msg += json.dumps(body, indent=2)
            else:
                msg += str(body)
        
        msg += f"\n{'='*60}"
        
        if level == "ERROR":
            self.logger.error(msg)
        else:
            self.logger.info(msg)
    
    def log_flow_step(self, step: str, details: Dict[str, Any] = None):
        """Log a step in the MCP flow."""
        timestamp = datetime.now(UTC).isoformat()
        
        msg = f"\n🔄 FLOW STEP - {self.component} - {step}\n"
        msg += f"Timestamp: {timestamp}\n"
        
        if details:
            msg += "Details:\n"
            for key, value in details.items():
                msg += f"  {key}: {value}\n"
        
        self.logger.info(msg)
    
    def log_error(self, error: Exception, context: str = ""):
        """Log error with full context and traceback."""
        timestamp = datetime.now(UTC).isoformat()
        
        msg = f"\n❌ ERROR - {self.component} - {context}\n"
        msg += f"Timestamp: {timestamp}\n"
        msg += f"Error Type: {type(error).__name__}\n"
        msg += f"Error Message: {str(error)}\n"
        msg += f"Traceback:\n{traceback.format_exc()}"
        
        self.logger.error(msg)
    
    def log_discovery_result(self, discovery_result: Any):
        """Log MCP discovery result."""
        self.log_flow_step("Discovery Complete", {
            "resource_metadata_url": getattr(discovery_result, 'resource_metadata_url', 'N/A'),
            "authorization_server_url": getattr(discovery_result, 'authorization_server_url', 'N/A'),
            "registration_endpoint": getattr(discovery_result, 'registration_endpoint', 'N/A'),
            "token_endpoint": getattr(discovery_result, 'token_endpoint', 'N/A'),
        })
    
    def log_client_registration(self, client_response: Any):
        """Log client registration result."""
        self.log_flow_step("Client Registration Complete", {
            "client_id": getattr(client_response, 'client_id', 'N/A'),
            "client_name": getattr(client_response, 'client_name', 'N/A'),
            "grant_types": getattr(client_response, 'grant_types', []),
            "scopes": getattr(client_response, 'scopes', []),
        })


# Global loggers for each component
auth_server_logger = MCPLogger("AuthServer")
mcp_client_logger = MCPLogger("MCPClient")
unified_server_logger = MCPLogger("UnifiedServer")
discovery_logger = MCPLogger("Discovery")
