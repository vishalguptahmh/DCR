"""
Airport Data Loader

Utility functions to load and format airport data from the airports.json file.
This module ensures consistent airport data access across the application.
"""

import json
import os
from typing import Dict, Any

def load_airports_data() -> Dict[str, Any]:
    """
    Load airports data from the airports.json file.
    
    Returns:
        Dict[str, Any]: Airport data with metadata
    """
    try:
        # Get the path to the airports data file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        airports_file = os.path.join(current_dir, "airports.json")
        
        with open(airports_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Add metadata if not present
        if "metadata" not in data:
            data["metadata"] = {
                "total_airports": len(data.get("airports", {})),
                "last_updated": "2024-09-07",
                "version": "1.0.0",
                "source": "VG Flight Booking System"
            }
        
        return data
        
    except (FileNotFoundError, json.JSONDecodeError) as e:
        # Fallback to basic data if file is not found
        return {
            "airports": {
                "HYD": {"code": "HYD", "name": "Rajiv Gandhi International", "city": "Hyderabad", "country": "India"},
                "DEL": {"code": "DEL", "name": "Indira Gandhi International", "city": "Delhi", "country": "India"},
                "BOM": {"code": "BOM", "name": "Chhatrapati Shivaji Maharaj International", "city": "Mumbai", "country": "India"},
                "PNQ": {"code": "PNQ", "name": "Pune International", "city": "Pune", "country": "India"}
            },
            "metadata": {"total_airports": 4, "version": "fallback", "error": str(e)}
        }


def format_airports_for_mcp(airports_data: Dict[str, Any]) -> str:
    """
    Format airports data for MCP resource display.
    
    Args:
        airports_data: Raw airports data from JSON
        
    Returns:
        str: Formatted airport information for MCP
    """
    header = """
╔══════════════════════════════════════════════════════════╗
║              VG Flight Booking System                    ║
║              Available Airports Database                 ║
║              🔐 OAuth Authentication Required            ║
╚══════════════════════════════════════════════════════════╝
"""
    
    formatted_output = header + "\n# Airport Information Database\n\n"
    
    for code, airport in airports_data["airports"].items():
        formatted_output += f"## {code} - {airport['name']}\n"
        formatted_output += f"**Location**: {airport['city']}, {airport['country']}\n"
        
        if 'timezone' in airport:
            formatted_output += f"**Timezone**: {airport['timezone']}\n"
        
        if 'coordinates' in airport:
            coords = airport['coordinates']
            lat = coords.get('latitude', 'N/A')
            lng = coords.get('longitude', 'N/A')
            formatted_output += f"**Coordinates**: {lat}, {lng}\n"
        
        if 'facilities' in airport:
            formatted_output += f"**Facilities**: {', '.join(airport['facilities'])}\n"
        
        if 'airlines' in airport:
            formatted_output += f"**Airlines**: {', '.join(airport['airlines'])}\n"
        
        formatted_output += "\n---\n\n"
    
    # Add metadata
    metadata = airports_data.get("metadata", {})
    formatted_output += f"**Total Airports**: {metadata.get('total_airports', len(airports_data['airports']))}\n"
    formatted_output += f"**Last Updated**: {metadata.get('last_updated', 'N/A')}\n"
    formatted_output += f"**Data Version**: {metadata.get('version', 'N/A')}\n"
    formatted_output += f"**Security Level**: OAuth Authentication Required\n"
    formatted_output += f"**System**: VG Flight Booking MCP Server\n"
    
    return formatted_output


def get_airport_codes() -> list:
    """
    Get list of available airport codes.
    
    Returns:
        list: List of airport codes
    """
    try:
        data = load_airports_data()
        return list(data["airports"].keys())
    except Exception:
        return ["HYD", "DEL", "BOM", "PNQ"]  # Fallback


def get_airport_by_code(code: str) -> Dict[str, Any]:
    """
    Get airport information by airport code.
    
    Args:
        code: Airport code (e.g., 'DEL', 'BOM')
        
    Returns:
        Dict[str, Any]: Airport information or None if not found
    """
    try:
        data = load_airports_data()
        return data["airports"].get(code.upper())
    except Exception:
        return None
