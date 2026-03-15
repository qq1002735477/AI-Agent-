"""Verification script to test the basic setup."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("AI Agent Learning Platform - Setup Verification")
print("=" * 60)

# Test 1: Import configuration module
print("\n[1/5] Testing configuration module...")
try:
    from src.config import ConfigManager
    print("✓ Configuration module imported successfully")
except Exception as e:
    print(f"✗ Failed to import configuration module: {e}")
    sys.exit(1)

# Test 2: Import database module
print("\n[2/5] Testing database module...")
try:
    from src.database import DatabaseManager
    print("✓ Database module imported successfully")
except Exception as e:
    print(f"✗ Failed to import database module: {e}")
    sys.exit(1)

# Test 3: Import logging module
print("\n[3/5] Testing logging module...")
try:
    from src.utils import StructuredLogger, setup_logging
    print("✓ Logging module imported successfully")
except Exception as e:
    print(f"✗ Failed to import logging module: {e}")
    sys.exit(1)

# Test 4: Test configuration loading
print("\n[4/5] Testing configuration loading...")
try:
    import tempfile
    import yaml
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        config_data = {
            'test': {'key': 'value'},
            'database': {'url': 'sqlite:///test.db'}
        }
        yaml.dump(config_data, f)
        temp_path = f.name
    
    config = ConfigManager(temp_path)
    assert config.get('test.key') == 'value'
    
    import os
    os.unlink(temp_path)
    
    print("✓ Configuration loading works correctly")
except Exception as e:
    print(f"✗ Configuration loading failed: {e}")
    sys.exit(1)

# Test 5: Test database connection
print("\n[5/5] Testing database connection...")
try:
    import tempfile
    from pathlib import Path
    
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test.db"
    db_url = f"sqlite:///{db_path}"
    
    db_manager = DatabaseManager(db_url)
    assert db_manager.test_connection() is True
    db_manager.close()
    
    # Cleanup
    import shutil
    import time
    time.sleep(0.1)  # Give time for connections to close
    try:
        shutil.rmtree(temp_dir)
    except:
        pass  # Ignore cleanup errors on Windows
    
    print("✓ Database connection works correctly")
except Exception as e:
    print(f"✗ Database connection failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✓ All verification tests passed!")
print("=" * 60)
print("\nThe project foundation is set up correctly.")
print("\nNext steps:")
print("1. Copy .env.example to .env and configure your settings")
print("2. Install dependencies: pip install -r requirements.txt")
print("3. Run the application: python main.py")
print("=" * 60)
