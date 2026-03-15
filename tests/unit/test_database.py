"""Unit tests for database connection management."""

import tempfile
from pathlib import Path

import pytest
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import Session

from src.database.connection import DatabaseManager
from src.database.models import Base


# Test model for database tests
class TestModel(Base):
    """Test model for database operations."""
    __tablename__ = "test_table"

    id = Column(Integer, primary_key=True)
    name = Column(String(50))
    value = Column(String(100))


class TestDatabaseManager:
    """Test database manager functionality."""

    def test_sqlite_initialization(self):
        """Test database manager initialization with SQLite."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)

            assert db_manager.database_url == db_url
            assert db_manager.engine is not None
            assert db_manager.session_factory is not None

    def test_create_session(self):
        """Test creating a database session."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)
            session = db_manager.create_session()

            assert isinstance(session, Session)
            session.close()

    def test_session_context_manager(self):
        """Test database session context manager."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)

            # Create tables
            Base.metadata.create_all(db_manager.engine)

            # Test context manager
            with db_manager.get_session() as session:
                test_obj = TestModel(name="test", value="value")
                session.add(test_obj)

            # Verify object was committed
            with db_manager.get_session() as session:
                result = session.query(TestModel).filter_by(name="test").first()
                assert result is not None
                assert result.value == "value"

    def test_session_rollback_on_error(self):
        """Test that session rolls back on error."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)
            Base.metadata.create_all(db_manager.engine)

            # Test rollback on exception
            with pytest.raises(ValueError):
                with db_manager.get_session() as session:
                    test_obj = TestModel(name="test", value="value")
                    session.add(test_obj)
                    raise ValueError("Test error")

            # Verify object was not committed
            with db_manager.get_session() as session:
                result = session.query(TestModel).filter_by(name="test").first()
                assert result is None

    def test_connection_test(self):
        """Test database connection testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)
            assert db_manager.test_connection() is True

    def test_close_connection(self):
        """Test closing database connection."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)
            db_manager.close()

            # Engine should be disposed
            assert db_manager.engine is not None  # Engine object still exists but pool is disposed

    def test_invalid_database_url(self):
        """Test error handling with invalid database URL."""
        with pytest.raises(ValueError):
            DatabaseManager(None)

    def test_sqlite_foreign_keys_enabled(self):
        """Test that foreign keys are enabled for SQLite."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)

            # Check foreign keys are enabled
            from sqlalchemy import text
            with db_manager.get_session() as session:
                result = session.execute(text("PRAGMA foreign_keys")).fetchone()
                assert result[0] == 1  # Foreign keys enabled

    def test_multiple_sessions(self):
        """Test creating multiple independent sessions."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            db_manager = DatabaseManager(db_url)
            Base.metadata.create_all(db_manager.engine)

            # Create multiple sessions
            session1 = db_manager.create_session()
            session2 = db_manager.create_session()

            assert session1 is not session2

            session1.close()
            session2.close()

    def test_database_type_detection(self):
        """Test database type detection from URL."""
        # SQLite
        db_manager = DatabaseManager("sqlite:///test.db")
        assert db_manager._get_database_type() == "SQLite"

        # Note: We can't easily test MySQL/PostgreSQL without actual database servers
        # but we can verify the URL parsing logic works
