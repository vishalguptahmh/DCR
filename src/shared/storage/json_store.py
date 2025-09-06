"""
JSON-based client storage implementation.

This module provides persistent storage for dynamically registered OAuth clients
using JSON files with full CRUD operations, data validation, and concurrent access handling.
"""

import json
import os
import shutil
import logging
import threading
from datetime import datetime, UTC
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class ClientStorageError(Exception):
    """Exception raised for client storage operations."""
    pass


@dataclass
class StorageConfig:
    """Configuration for JSON client storage."""
    db_path: str
    backup_dir: Optional[str] = None
    auto_backup: bool = True
    max_backups: int = 10
    protected_fields: List[str] = None
    
    def __post_init__(self):
        if self.protected_fields is None:
            self.protected_fields = ["client_id", "client_secret", "created_at"]


class JSONClientStore:
    """JSON-based client storage with CRUD operations and concurrent access handling."""
    
    def __init__(self, db_path: str, config: Optional[StorageConfig] = None):
        """
        Initialize JSON client store.
        
        Args:
            db_path: Path to JSON database file
            config: Storage configuration options
        """
        self.db_path = Path(db_path)
        self.config = config or StorageConfig(db_path=db_path)
        self._lock = threading.RLock()
        
        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize empty database if it doesn't exist
        if not self.db_path.exists():
            self._write_database({})
            
        logger.info(f"JSON client store initialized: {self.db_path}")
    
    def _read_database(self) -> Dict[str, Any]:
        """Read and parse the JSON database file."""
        try:
            if not self.db_path.exists() or self.db_path.stat().st_size == 0:
                logger.debug("Database file is empty or doesn't exist, returning empty dict")
                return {}
                
            with open(self.db_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.debug(f"Read {len(data)} clients from database")
                return data
        except json.JSONDecodeError as e:
            logger.error(f"Database corruption detected: {e}")
            raise ClientStorageError(f"Database file is corrupted: {e}")
        except FileNotFoundError:
            logger.warning("Database file not found, initializing empty database")
            return {}
        except Exception as e:
            logger.error(f"Failed to read database: {e}")
            raise ClientStorageError(f"Failed to read database: {e}")
    
    def _write_database(self, data: Dict[str, Any]) -> None:
        """Write data to the JSON database file."""
        try:
            # Create backup if auto_backup is enabled
            if self.config.auto_backup and self.db_path.exists():
                self._create_backup_internal()
            
            # Write to temporary file first, then rename (atomic operation)
            temp_path = self.db_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            
            # Atomic rename
            temp_path.replace(self.db_path)
            logger.debug(f"Wrote {len(data)} clients to database")
            
        except Exception as e:
            logger.error(f"Failed to write database: {e}")
            # Clean up temp file if it exists
            if 'temp_path' in locals() and temp_path.exists():
                temp_path.unlink()
            raise ClientStorageError(f"Failed to write database: {e}")
    
    def _validate_client_data(self, client_data: Dict[str, Any]) -> None:
        """Validate client data before storage."""
        required_fields = ["client_id", "client_name", "provider"]
        
        for field in required_fields:
            if field not in client_data or not client_data[field]:
                raise ClientStorageError(f"Required field '{field}' is missing or empty")
        
        # Validate client_id format
        client_id = client_data["client_id"]
        if not isinstance(client_id, str) or len(client_id) < 3:
            raise ClientStorageError("client_id must be a string with at least 3 characters")
        
        # Validate provider
        valid_providers = ["mock", "keycloak", "okta", "custom"]
        provider = client_data.get("provider")
        if provider not in valid_providers:
            raise ClientStorageError(f"Invalid provider '{provider}'. Must be one of: {valid_providers}")
        
        # Validate redirect_uris if present
        if "redirect_uris" in client_data:
            redirect_uris = client_data["redirect_uris"]
            if not isinstance(redirect_uris, list) or len(redirect_uris) == 0:
                raise ClientStorageError("redirect_uris must be a non-empty list")
    
    def create_client(self, client_data: Dict[str, Any]) -> str:
        """
        Create a new client in the store.
        
        Args:
            client_data: Client information dictionary
            
        Returns:
            str: The client_id of the created client
            
        Raises:
            ClientStorageError: If client already exists or data is invalid
        """
        with self._lock:
            # Validate client data
            self._validate_client_data(client_data)
            
            client_id = client_data["client_id"]
            
            # Read current database
            data = self._read_database()
            
            # Check if client already exists
            if client_id in data:
                raise ClientStorageError(f"Client with ID '{client_id}' already exists")
            
            # Add timestamps
            now = datetime.now(UTC).isoformat()
            client_data["created_at"] = now
            client_data["updated_at"] = now
            
            # Set default status
            if "status" not in client_data:
                client_data["status"] = "active"
            
            # Store client
            data[client_id] = client_data
            self._write_database(data)
            
            logger.info(f"Client created: {client_id}")
            return client_id
    
    def get_client(self, client_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a client by ID.
        
        Args:
            client_id: The client ID to retrieve
            
        Returns:
            dict: Client data if found, None otherwise
        """
        with self._lock:
            data = self._read_database()
            client = data.get(client_id)
            
            if client:
                logger.debug(f"Client retrieved: {client_id}")
            else:
                logger.debug(f"Client not found: {client_id}")
                
            return client
    
    def update_client(self, client_id: str, updates: Dict[str, Any], 
                     allow_protected: bool = False) -> bool:
        """
        Update an existing client.
        
        Args:
            client_id: The client ID to update
            updates: Dictionary of fields to update
            allow_protected: Whether to allow updating protected fields
            
        Returns:
            bool: True if client was updated, False if not found
            
        Raises:
            ClientStorageError: If trying to update protected fields
        """
        with self._lock:
            data = self._read_database()
            
            if client_id not in data:
                logger.warning(f"Attempted to update non-existent client: {client_id}")
                return False
            
            # Check for protected fields
            if not allow_protected:
                protected_fields = set(self.config.protected_fields)
                update_fields = set(updates.keys())
                forbidden_fields = protected_fields & update_fields
                
                if forbidden_fields:
                    raise ClientStorageError(
                        f"Cannot update protected fields: {', '.join(forbidden_fields)}"
                    )
            
            # Update client data
            client_data = data[client_id]
            client_data.update(updates)
            client_data["updated_at"] = datetime.now(UTC).isoformat()
            
            self._write_database(data)
            
            logger.info(f"Client updated: {client_id}")
            return True
    
    def delete_client(self, client_id: str) -> bool:
        """
        Delete a client from the store.
        
        Args:
            client_id: The client ID to delete
            
        Returns:
            bool: True if client was deleted, False if not found
        """
        with self._lock:
            data = self._read_database()
            
            if client_id not in data:
                logger.warning(f"Attempted to delete non-existent client: {client_id}")
                return False
            
            del data[client_id]
            self._write_database(data)
            
            logger.info(f"Client deleted: {client_id}")
            return True
    
    def list_clients(self, filter_fn: Optional[Callable[[Dict], bool]] = None,
                    offset: int = 0, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        List all clients with optional filtering and pagination.
        
        Args:
            filter_fn: Optional function to filter clients
            offset: Number of clients to skip
            limit: Maximum number of clients to return
            
        Returns:
            list: List of client data dictionaries
        """
        with self._lock:
            data = self._read_database()
            clients = list(data.values())
            
            # Apply filter if provided
            if filter_fn:
                clients = [client for client in clients if filter_fn(client)]
            
            # Sort by created_at timestamp
            clients.sort(key=lambda c: c.get("created_at", ""), reverse=True)
            
            # Apply pagination
            if limit is not None:
                clients = clients[offset:offset + limit]
            else:
                clients = clients[offset:]
            
            logger.debug(f"Listed {len(clients)} clients (offset={offset}, limit={limit})")
            return clients
    
    def search_clients(self, query: str) -> List[Dict[str, Any]]:
        """
        Search clients by name, provider, or other fields.
        
        Args:
            query: Search query string
            
        Returns:
            list: List of matching client data dictionaries
        """
        query_lower = query.lower()
        
        def search_filter(client: Dict[str, Any]) -> bool:
            searchable_fields = [
                client.get("client_name", ""),
                client.get("provider", ""),
                client.get("client_id", "")
            ]
            
            # For status, do exact match to avoid "active" matching "inactive"
            status_match = client.get("status", "").lower() == query_lower
            
            # For other fields, do substring match
            field_match = any(query_lower in str(field).lower() for field in searchable_fields)
            
            return status_match or field_match
        
        return self.list_clients(filter_fn=search_filter)
    
    def count_clients(self, filter_fn: Optional[Callable[[Dict], bool]] = None) -> int:
        """
        Count clients with optional filtering.
        
        Args:
            filter_fn: Optional function to filter clients
            
        Returns:
            int: Number of matching clients
        """
        with self._lock:
            data = self._read_database()
            clients = list(data.values())
            
            if filter_fn:
                clients = [client for client in clients if filter_fn(client)]
            
            return len(clients)
    
    def create_backup(self) -> str:
        """
        Create a backup of the current database.
        
        Returns:
            str: Path to the backup file
        """
        with self._lock:
            return self._create_backup_internal()
    
    def _create_backup_internal(self) -> str:
        """Internal method to create backup (assumes lock is held)."""
        if not self.db_path.exists():
            raise ClientStorageError("Database file does not exist")
        
        # Create backup directory if it doesn't exist
        backup_dir = Path(self.config.backup_dir) if self.config.backup_dir else self.db_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate backup filename with timestamp
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        backup_filename = f"clients_backup_{timestamp}.json"
        backup_path = backup_dir / backup_filename
        
        # Copy database file to backup location
        shutil.copy2(self.db_path, backup_path)
        
        # Clean up old backups if max_backups is set
        if self.config.max_backups > 0:
            self._cleanup_old_backups(backup_dir)
        
        logger.info(f"Database backup created: {backup_path}")
        return str(backup_path)
    
    def _cleanup_old_backups(self, backup_dir: Path) -> None:
        """Remove old backup files exceeding max_backups limit."""
        backup_files = list(backup_dir.glob("clients_backup_*.json"))
        backup_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        
        # Remove excess backups
        for old_backup in backup_files[self.config.max_backups:]:
            old_backup.unlink()
            logger.debug(f"Removed old backup: {old_backup}")
    
    def restore_from_backup(self, backup_path: str) -> None:
        """
        Restore database from a backup file.
        
        Args:
            backup_path: Path to the backup file to restore from
        """
        with self._lock:
            backup_path = Path(backup_path)
            
            if not backup_path.exists():
                raise ClientStorageError(f"Backup file does not exist: {backup_path}")
            
            # Validate backup file by trying to load it
            try:
                with open(backup_path, 'r', encoding='utf-8') as f:
                    backup_data = json.load(f)
            except json.JSONDecodeError as e:
                raise ClientStorageError(f"Backup file is corrupted: {e}")
            
            # Create backup of current database before restore
            if self.db_path.exists():
                current_backup = self._create_backup_internal()
                logger.info(f"Current database backed up to: {current_backup}")
            
            # Restore from backup
            shutil.copy2(backup_path, self.db_path)
            
            logger.info(f"Database restored from backup: {backup_path}")
    
    def export_clients(self, filter_fn: Optional[Callable[[Dict], bool]] = None) -> Dict[str, Any]:
        """
        Export client data for backup or migration.
        
        Args:
            filter_fn: Optional function to filter clients for export
            
        Returns:
            dict: Exported client data
        """
        with self._lock:
            data = self._read_database()
            
            if filter_fn:
                filtered_data = {
                    client_id: client_data 
                    for client_id, client_data in data.items()
                    if filter_fn(client_data)
                }
                return filtered_data
            
            return data.copy()
    
    def import_clients(self, import_data: Dict[str, Any], 
                      overwrite_existing: bool = False) -> Dict[str, str]:
        """
        Import client data from exported data.
        
        Args:
            import_data: Exported client data to import
            overwrite_existing: Whether to overwrite existing clients
            
        Returns:
            dict: Import results with status for each client
        """
        with self._lock:
            data = self._read_database()
            results = {}
            
            for client_id, client_data in import_data.items():
                try:
                    # Validate client data
                    self._validate_client_data(client_data)
                    
                    if client_id in data and not overwrite_existing:
                        results[client_id] = "skipped - already exists"
                        continue
                    
                    # Import client
                    data[client_id] = client_data
                    action = "updated" if client_id in data else "imported"
                    results[client_id] = action
                    
                except Exception as e:
                    results[client_id] = f"error - {str(e)}"
            
            # Write updated database
            self._write_database(data)
            
            logger.info(f"Import completed: {len(results)} clients processed")
            return results
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics and health information.
        
        Returns:
            dict: Storage statistics
        """
        with self._lock:
            data = self._read_database()
            
            stats = {
                "total_clients": len(data),
                "database_size_bytes": self.db_path.stat().st_size if self.db_path.exists() else 0,
                "database_path": str(self.db_path),
                "last_modified": datetime.fromtimestamp(
                    self.db_path.stat().st_mtime, tz=UTC
                ).isoformat() if self.db_path.exists() else None,
            }
            
            # Count clients by status
            status_counts = {}
            provider_counts = {}
            
            for client in data.values():
                status = client.get("status", "unknown")
                provider = client.get("provider", "unknown")
                
                status_counts[status] = status_counts.get(status, 0) + 1
                provider_counts[provider] = provider_counts.get(provider, 0) + 1
            
            stats["clients_by_status"] = status_counts
            stats["clients_by_provider"] = provider_counts
            
            return stats
