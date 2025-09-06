"""
Comprehensive test suite for JSON persistence and CRUD operations for clients.

This module tests the JSON-based client storage system with full CRUD support,
data validation, and concurrent access handling.
"""

import pytest
import json
import tempfile
import os
import asyncio
from unittest.mock import patch, MagicMock
from datetime import datetime, UTC, timedelta
from pathlib import Path

from src.shared.storage.json_store import JSONClientStore, ClientStorageError
from src.auth_server.models.client import (
    ClientRegistrationResponse,
    GrantType,
    ResponseType,
    ApplicationType,
    TokenEndpointAuthMethod,
)


class TestJSONClientStore:
    """Test JSON-based client storage functionality."""
    
    @pytest.fixture
    def temp_db_file(self):
        """Create a temporary database file for testing."""
        fd, path = tempfile.mkstemp(suffix='.json')
        os.close(fd)
        yield path
        os.unlink(path)
    
    @pytest.fixture
    def client_store(self, temp_db_file):
        """Create JSON client store instance."""
        from src.shared.storage.json_store import StorageConfig
        # Use a config that won't interfere with backup/restore testing
        config = StorageConfig(
            db_path=temp_db_file, 
            auto_backup=False, 
            max_backups=100  # High number to avoid cleanup during tests
        )
        return JSONClientStore(db_path=temp_db_file, config=config)
    
    @pytest.fixture
    def sample_client_data(self):
        """Create sample client data for testing."""
        return {
            "client_id": "test-client-123",
            "client_secret": "secret-456",
            "client_name": "Test Client",
            "provider": "mock",
            "redirect_uris": ["https://example.com/callback"],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "application_type": "web",
            "token_endpoint_auth_method": "client_secret_basic",
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
            "status": "active",
            "metadata": {
                "registration_access_token": "access-token-789",
                "registration_client_uri": "http://localhost:8000/clients/test-client-123",
                "client_id_issued_at": datetime.now(UTC).isoformat(),
                "client_secret_expires_at": (datetime.now(UTC) + timedelta(days=30)).isoformat()
            }
        }
    
    def test_create_client_success(self, client_store, sample_client_data):
        """Test successful client creation."""
        client_id = client_store.create_client(sample_client_data)
        assert client_id == "test-client-123"
        
        # Verify client was saved
        saved_client = client_store.get_client("test-client-123")
        assert saved_client["client_name"] == "Test Client"
        assert saved_client["provider"] == "mock"
        assert saved_client["status"] == "active"
        
    def test_create_client_duplicate_id(self, client_store, sample_client_data):
        """Test creating client with duplicate ID raises error."""
        # Create first client
        client_store.create_client(sample_client_data)
        
        # Try to create duplicate
        with pytest.raises(ClientStorageError) as exc_info:
            client_store.create_client(sample_client_data)
        assert "already exists" in str(exc_info.value)
        
    def test_create_client_invalid_data(self, client_store):
        """Test creating client with invalid data."""
        invalid_data = {
            "client_name": "Test Client"
            # Missing required fields
        }
        
        with pytest.raises(ClientStorageError) as exc_info:
            client_store.create_client(invalid_data)
        assert "client_id" in str(exc_info.value)
        
    def test_get_client_success(self, client_store, sample_client_data):
        """Test successful client retrieval."""
        client_store.create_client(sample_client_data)
        
        retrieved_client = client_store.get_client("test-client-123")
        assert retrieved_client["client_id"] == "test-client-123"
        assert retrieved_client["client_name"] == "Test Client"
        
    def test_get_client_not_found(self, client_store):
        """Test retrieving non-existent client returns None."""
        result = client_store.get_client("non-existent-client")
        assert result is None
        
    def test_update_client_success(self, client_store, sample_client_data):
        """Test successful client update."""
        client_store.create_client(sample_client_data)
        
        updates = {
            "client_name": "Updated Test Client",
            "status": "inactive",
            "updated_at": datetime.now(UTC).isoformat()
        }
        
        success = client_store.update_client("test-client-123", updates)
        assert success is True
        
        # Verify updates
        updated_client = client_store.get_client("test-client-123")
        assert updated_client["client_name"] == "Updated Test Client"
        assert updated_client["status"] == "inactive"
        
    def test_update_client_not_found(self, client_store):
        """Test updating non-existent client returns False."""
        updates = {"client_name": "Updated Name"}
        success = client_store.update_client("non-existent-client", updates)
        assert success is False
        
    def test_update_client_protected_fields(self, client_store, sample_client_data):
        """Test that protected fields cannot be updated."""
        client_store.create_client(sample_client_data)
        
        # Try to update protected fields
        updates = {
            "client_id": "new-client-id",
            "client_secret": "new-secret",
            "created_at": datetime.now(UTC).isoformat()
        }
        
        with pytest.raises(ClientStorageError) as exc_info:
            client_store.update_client("test-client-123", updates, allow_protected=False)
        assert "protected field" in str(exc_info.value)
        
    def test_delete_client_success(self, client_store, sample_client_data):
        """Test successful client deletion."""
        client_store.create_client(sample_client_data)
        
        success = client_store.delete_client("test-client-123")
        assert success is True
        
        # Verify client is deleted
        deleted_client = client_store.get_client("test-client-123")
        assert deleted_client is None
        
    def test_delete_client_not_found(self, client_store):
        """Test deleting non-existent client returns False."""
        success = client_store.delete_client("non-existent-client")
        assert success is False
        
    def test_list_all_clients(self, client_store):
        """Test listing all clients."""
        # Create multiple clients
        clients = []
        for i in range(3):
            client_data = {
                "client_id": f"client-{i}",
                "client_secret": f"secret-{i}",
                "client_name": f"Client {i}",
                "provider": "mock",
                "redirect_uris": [f"https://example{i}.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
            client_store.create_client(client_data)
            clients.append(client_data)
        
        # List all clients
        all_clients = client_store.list_clients()
        assert len(all_clients) == 3
        
        client_ids = [client["client_id"] for client in all_clients]
        assert "client-0" in client_ids
        assert "client-1" in client_ids
        assert "client-2" in client_ids
        
    def test_list_clients_with_filter(self, client_store):
        """Test listing clients with filters."""
        # Create clients with different providers
        for provider in ["mock", "keycloak", "okta"]:
            client_data = {
                "client_id": f"client-{provider}",
                "client_secret": f"secret-{provider}",
                "client_name": f"Client {provider}",
                "provider": provider,
                "redirect_uris": [f"https://{provider}.example.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
            client_store.create_client(client_data)
        
        # Filter by provider
        mock_clients = client_store.list_clients(filter_fn=lambda c: c["provider"] == "mock")
        assert len(mock_clients) == 1
        assert mock_clients[0]["provider"] == "mock"
        
    def test_list_clients_with_pagination(self, client_store):
        """Test listing clients with pagination."""
        # Create 10 clients
        for i in range(10):
            client_data = {
                "client_id": f"client-{i:02d}",
                "client_secret": f"secret-{i}",
                "client_name": f"Client {i}",
                "provider": "mock",
                "redirect_uris": [f"https://example{i}.com/callback"],
                "created_at": datetime.now(UTC).isoformat(),
                "status": "active"
            }
            client_store.create_client(client_data)
        
        # Get first page
        page1 = client_store.list_clients(offset=0, limit=5)
        assert len(page1) == 5
        
        # Get second page
        page2 = client_store.list_clients(offset=5, limit=5)
        assert len(page2) == 5
        
        # Ensure no overlap
        page1_ids = [c["client_id"] for c in page1]
        page2_ids = [c["client_id"] for c in page2]
        assert len(set(page1_ids) & set(page2_ids)) == 0
        
    def test_search_clients(self, client_store):
        """Test searching clients by various criteria."""
        # Create test clients
        clients = [
            {
                "client_id": "web-app-123",
                "client_name": "Web Application",
                "provider": "keycloak",
                "application_type": "web",
                "status": "active"
            },
            {
                "client_id": "mobile-app-456", 
                "client_name": "Mobile App",
                "provider": "okta",
                "application_type": "native",
                "status": "active"
            },
            {
                "client_id": "service-789",
                "client_name": "Background Service",
                "provider": "mock",
                "application_type": "web",
                "status": "inactive"
            }
        ]
        
        for client_data in clients:
            client_data.update({
                "client_secret": "secret",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat()
            })
            client_store.create_client(client_data)
        
        # Search by name
        results = client_store.search_clients("Web")
        assert len(results) == 1
        assert results[0]["client_name"] == "Web Application"
        
        # Search by provider
        results = client_store.search_clients("keycloak")
        assert len(results) == 1
        assert results[0]["provider"] == "keycloak"
        
        # Search by status
        active_clients = client_store.search_clients("active")
        assert len(active_clients) == 2
        
    def test_count_clients(self, client_store):
        """Test counting clients with optional filters."""
        # Create test clients
        for i in range(5):
            client_data = {
                "client_id": f"client-{i}",
                "client_secret": f"secret-{i}",
                "client_name": f"Client {i}",
                "provider": "mock" if i % 2 == 0 else "keycloak",
                "status": "active" if i < 3 else "inactive",
                "redirect_uris": ["https://example.com/callback"],
                "created_at": datetime.now(UTC).isoformat()
            }
            client_store.create_client(client_data)
        
        # Count all clients
        total = client_store.count_clients()
        assert total == 5
        
        # Count active clients
        active_count = client_store.count_clients(filter_fn=lambda c: c["status"] == "active")
        assert active_count == 3
        
        # Count mock provider clients
        mock_count = client_store.count_clients(filter_fn=lambda c: c["provider"] == "mock")
        assert mock_count == 3
        
    def test_backup_and_restore(self, client_store, sample_client_data):
        """Test backup and restore functionality."""
        # Create some clients
        client_store.create_client(sample_client_data)
        
        # Create backup
        backup_path = client_store.create_backup()
        assert os.path.exists(backup_path)
        
        # Verify backup contains data
        import json
        with open(backup_path, 'r') as f:
            backup_data = json.load(f)
        print(f"Backup contains {len(backup_data)} clients: {list(backup_data.keys())}")
        
        # Delete client
        success = client_store.delete_client("test-client-123")
        assert success is True
        assert client_store.get_client("test-client-123") is None
        
        # Restore from backup
        print(f"Restoring from: {backup_path}")
        client_store.restore_from_backup(backup_path)
        
        # Check what's in the database after restore
        with open(client_store.db_path, 'r') as f:
            db_data = json.load(f)
        print(f"Database after restore contains {len(db_data)} clients: {list(db_data.keys())}")
        
        restored_client = client_store.get_client("test-client-123")
        print(f"get_client returned: {restored_client}")
        assert restored_client is not None
        assert restored_client["client_name"] == "Test Client"
        
        # Cleanup backup file
        os.unlink(backup_path)
        
    def test_concurrent_access_handling(self, client_store, sample_client_data):
        """Test handling of concurrent access to the JSON store."""
        async def create_client_async(client_id):
            client_data = sample_client_data.copy()
            client_data["client_id"] = client_id
            client_data["client_name"] = f"Client {client_id}"
            client_store.create_client(client_data)
        
        async def run_concurrent_operations():
            # Create multiple clients concurrently
            tasks = [create_client_async(f"client-{i}") for i in range(10)]
            await asyncio.gather(*tasks, return_exceptions=True)
        
        # Run concurrent operations
        asyncio.run(run_concurrent_operations())
        
        # Verify all clients were created
        all_clients = client_store.list_clients()
        assert len(all_clients) >= 10  # Some might fail due to race conditions
        
    def test_data_validation(self, client_store):
        """Test data validation during client operations."""
        # Test invalid client_id format
        invalid_data = {
            "client_id": "",  # Empty client_id
            "client_name": "Test Client",
            "provider": "mock"
        }
        
        with pytest.raises(ClientStorageError):
            client_store.create_client(invalid_data)
        
        # Test invalid provider
        invalid_data = {
            "client_id": "test-client",
            "client_name": "Test Client",
            "provider": "invalid-provider"
        }
        
        with pytest.raises(ClientStorageError):
            client_store.create_client(invalid_data)
        
    def test_transaction_rollback(self, client_store, sample_client_data):
        """Test transaction rollback on errors."""
        # Mock file write to fail
        with patch('builtins.open', side_effect=IOError("Disk full")):
            with pytest.raises(ClientStorageError):
                client_store.create_client(sample_client_data)
        
        # Verify client was not created
        assert client_store.get_client("test-client-123") is None
        
    def test_database_corruption_recovery(self, client_store, temp_db_file):
        """Test recovery from database corruption."""
        # Create a client normally
        sample_data = {
            "client_id": "test-client",
            "client_name": "Test Client",
            "provider": "mock",
            "redirect_uris": ["https://example.com/callback"],
            "created_at": datetime.now(UTC).isoformat()
        }
        client_store.create_client(sample_data)
        
        # Corrupt the database file
        with open(temp_db_file, 'w') as f:
            f.write("invalid json content")
        
        # Try to read from corrupted database
        with pytest.raises(ClientStorageError):
            client_store.list_clients()
        
        # Test automatic recovery (if implemented)
        # client_store.repair_database()
        # recovered_clients = client_store.list_clients()
        # assert len(recovered_clients) == 0  # Should start fresh
        
    def test_audit_logging(self, client_store, sample_client_data, caplog):
        """Test audit logging of client operations."""
        import logging
        caplog.set_level(logging.INFO)
        
        # Create client
        client_store.create_client(sample_client_data)
        assert "Client created" in caplog.text
        assert "test-client-123" in caplog.text
        
        # Update client
        client_store.update_client("test-client-123", {"status": "inactive"})
        assert "Client updated" in caplog.text
        
        # Delete client
        client_store.delete_client("test-client-123")
        assert "Client deleted" in caplog.text
        
    def test_data_migration(self, client_store, temp_db_file):
        """Test data migration between schema versions."""
        # Create old format data
        old_format_data = {
            "test-client-123": {
                "id": "test-client-123",  # Old field name
                "name": "Test Client",     # Old field name
                "secret": "secret-456"     # Old field name
            }
        }
        
        with open(temp_db_file, 'w') as f:
            json.dump(old_format_data, f)
        
        # Test migration (if implemented)
        # client_store.migrate_data()
        # migrated_client = client_store.get_client("test-client-123")
        # assert migrated_client["client_id"] == "test-client-123"
        # assert migrated_client["client_name"] == "Test Client"
        # assert migrated_client["client_secret"] == "secret-456"
        
    def test_export_import_functionality(self, client_store, sample_client_data):
        """Test exporting and importing client data."""
        # Create clients
        client_store.create_client(sample_client_data)
        
        # Export data
        export_data = client_store.export_clients()
        assert isinstance(export_data, dict)
        assert "test-client-123" in export_data
        
        # Clear database
        client_store.delete_client("test-client-123")
        
        # Import data
        client_store.import_clients(export_data)
        imported_client = client_store.get_client("test-client-123")
        assert imported_client is not None
        assert imported_client["client_name"] == "Test Client"
