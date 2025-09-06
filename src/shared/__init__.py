"""
Shared Module

Common utilities, configuration, and storage components used across all modules.
"""

from .config import get_settings, Settings
from .storage.json_store import JSONClientStore

__all__ = ["get_settings", "Settings", "JSONClientStore"]
