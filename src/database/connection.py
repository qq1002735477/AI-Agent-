"""Database connection management using SQLAlchemy."""

from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import Pool

from ..config import get_config
from ..utils import StructuredLogger

logger = StructuredLogger("DatabaseManager")


class DatabaseManager:
    """
    Manages database connections and sessions.

    Supports SQLite, MySQL, and PostgreSQL databases.
    """

    def __init__(self, database_url: Optional[str] = None):
        """
        Initialize database manager.

        Args:
            database_url: Database connection URL. If None, loads from config.
        """
        if database_url is None:
            config = get_config()
            db_config = config.get_database_config()
            database_url = db_config.get("url")
            self.pool_size = db_config.get("pool_size", 10)
            self.max_overflow = db_config.get("max_overflow", 20)
            self.pool_timeout = db_config.get("pool_timeout", 30)
            self.pool_recycle = db_config.get("pool_recycle", 3600)
        else:
            self.pool_size = 10
            self.max_overflow = 20
            self.pool_timeout = 30
            self.pool_recycle = 3600

        if not database_url:
            raise ValueError("Database URL is required")

        self.database_url = database_url
        self.engine: Optional[Engine] = None
        self.session_factory: Optional[sessionmaker] = None

        self._initialize_engine()

    def _initialize_engine(self) -> None:
        """Initialize SQLAlchemy engine with connection pooling."""
        # Determine if using SQLite
        is_sqlite = self.database_url.startswith("sqlite")

        # Create engine with appropriate settings
        if is_sqlite:
            # SQLite specific settings
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                echo=False
            )
            # Enable foreign keys for SQLite
            event.listen(self.engine, "connect", self._set_sqlite_pragma)
        else:
            # MySQL/PostgreSQL settings with connection pooling
            self.engine = create_engine(
                self.database_url,
                pool_size=self.pool_size,
                max_overflow=self.max_overflow,
                pool_timeout=self.pool_timeout,
                pool_recycle=self.pool_recycle,
                pool_pre_ping=True,  # Verify connections before using
                echo=False
            )

        # Create session factory
        self.session_factory = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False
        )

        logger.info(
            "Database engine initialized",
            database_type=self._get_database_type(),
            is_sqlite=is_sqlite
        )

    @staticmethod
    def _set_sqlite_pragma(dbapi_conn, connection_record):
        """Enable foreign key constraints for SQLite."""
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    def _get_database_type(self) -> str:
        """Get database type from URL."""
        if self.database_url.startswith("sqlite"):
            return "SQLite"
        elif self.database_url.startswith("mysql"):
            return "MySQL"
        elif self.database_url.startswith("postgresql"):
            return "PostgreSQL"
        else:
            return "Unknown"

    def create_session(self) -> Session:
        """
        Create a new database session.

        Returns:
            SQLAlchemy Session instance
        """
        if self.session_factory is None:
            raise RuntimeError("Database engine not initialized")

        return self.session_factory()

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Context manager for database sessions.

        Automatically commits on success and rolls back on error.

        Yields:
            SQLAlchemy Session instance

        Example:
            with db_manager.get_session() as session:
                session.add(model_instance)
        """
        session = self.create_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error("Database session error", error=e)
            raise
        finally:
            session.close()

    def close(self) -> None:
        """Close database engine and dispose of connection pool."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database engine closed")

    def test_connection(self) -> bool:
        """
        Test database connection.

        Returns:
            True if connection successful, False otherwise
        """
        try:
            with self.engine.connect() as conn:
                # Use text() for raw SQL
                from sqlalchemy import text
                conn.execute(text("SELECT 1"))
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error("Database connection test failed", error=e)
            return False


# Global database manager instance
_db_manager_instance: Optional[DatabaseManager] = None


def get_db_manager(database_url: Optional[str] = None) -> DatabaseManager:
    """
    Get global database manager instance.

    Args:
        database_url: Database URL (only used on first call)

    Returns:
        DatabaseManager instance
    """
    global _db_manager_instance
    if _db_manager_instance is None:
        _db_manager_instance = DatabaseManager(database_url)
    return _db_manager_instance


def get_db_session() -> Generator[Session, None, None]:
    """
    Dependency function for FastAPI to get database session.

    Yields:
        SQLAlchemy Session instance

    Example:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db_session)):
            return db.query(Item).all()
    """
    db_manager = get_db_manager()
    session = db_manager.create_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
