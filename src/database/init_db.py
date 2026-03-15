"""Database initialization utilities."""

from sqlalchemy import inspect
from .models import Base
from .connection import get_db_manager
from ..utils import StructuredLogger

logger = StructuredLogger("DatabaseInit")


def create_tables(drop_existing: bool = False):
    """
    Create all database tables.
    
    Args:
        drop_existing: If True, drop existing tables before creating new ones
    """
    db_manager = get_db_manager()
    engine = db_manager.engine
    
    if drop_existing:
        logger.warning("Dropping all existing tables")
        Base.metadata.drop_all(bind=engine)
    
    logger.info("Creating database tables")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")


def check_tables_exist() -> bool:
    """
    Check if all required tables exist in the database.
    
    Returns:
        True if all tables exist, False otherwise
    """
    db_manager = get_db_manager()
    engine = db_manager.engine
    inspector = inspect(engine)
    
    existing_tables = set(inspector.get_table_names())
    required_tables = set(Base.metadata.tables.keys())
    
    missing_tables = required_tables - existing_tables
    
    if missing_tables:
        logger.warning(f"Missing tables: {missing_tables}")
        return False
    
    logger.info("All required tables exist")
    return True


def get_table_info():
    """
    Get information about all database tables.
    
    Returns:
        Dictionary with table information
    """
    db_manager = get_db_manager()
    engine = db_manager.engine
    inspector = inspect(engine)
    
    table_info = {}
    
    for table_name in Base.metadata.tables.keys():
        columns = inspector.get_columns(table_name)
        indexes = inspector.get_indexes(table_name)
        foreign_keys = inspector.get_foreign_keys(table_name)
        
        table_info[table_name] = {
            "columns": [col["name"] for col in columns],
            "indexes": [idx["name"] for idx in indexes],
            "foreign_keys": [fk["name"] for fk in foreign_keys if fk.get("name")]
        }
    
    return table_info


if __name__ == "__main__":
    # Create tables when run as script
    create_tables()
    
    # Print table info
    info = get_table_info()
    print("\nDatabase Tables:")
    for table_name, details in info.items():
        print(f"\n{table_name}:")
        print(f"  Columns: {', '.join(details['columns'])}")
        print(f"  Indexes: {', '.join(details['indexes']) if details['indexes'] else 'None'}")
        print(f"  Foreign Keys: {', '.join(details['foreign_keys']) if details['foreign_keys'] else 'None'}")
