"""Unit tests for configuration management."""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from src.config.config_manager import ConfigManager


class TestConfigManager:
    """Test configuration manager functionality."""

    def test_load_config_from_yaml(self):
        """Test loading configuration from YAML file."""
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
                'database': {
                    'url': 'sqlite:///test.db',
                    'pool_size': 5
                },
                'logging': {
                    'level': 'DEBUG'
                }
            }
            yaml.dump(config_data, f)
            temp_config_path = f.name

        try:
            # Load configuration
            config = ConfigManager(temp_config_path)

            # Verify configuration loaded correctly
            assert config.get('database.url') == 'sqlite:///test.db'
            assert config.get('database.pool_size') == 5
            assert config.get('logging.level') == 'DEBUG'
        finally:
            # Cleanup
            os.unlink(temp_config_path)

    def test_get_with_default_value(self):
        """Test getting configuration with default value."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {'test': {'key': 'value'}}
            yaml.dump(config_data, f)
            temp_config_path = f.name

        try:
            config = ConfigManager(temp_config_path)

            # Existing key
            assert config.get('test.key') == 'value'

            # Non-existing key with default
            assert config.get('nonexistent.key', 'default') == 'default'
        finally:
            os.unlink(temp_config_path)

    def test_resolve_environment_variables(self):
        """Test resolving environment variables in configuration."""
        # Set test environment variable
        os.environ['TEST_VAR'] = 'test_value'
        os.environ['TEST_VAR_WITH_DEFAULT'] = 'env_value'

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
                'test': {
                    'env_var': '${TEST_VAR}',
                    'env_var_with_default': '${TEST_VAR_WITH_DEFAULT:default_value}',
                    'missing_var_with_default': '${MISSING_VAR:fallback_value}'
                }
            }
            yaml.dump(config_data, f)
            temp_config_path = f.name

        try:
            config = ConfigManager(temp_config_path)

            # Environment variable should be resolved
            assert config.get('test.env_var') == 'test_value'
            assert config.get('test.env_var_with_default') == 'env_value'
            assert config.get('test.missing_var_with_default') == 'fallback_value'
        finally:
            os.unlink(temp_config_path)
            del os.environ['TEST_VAR']
            del os.environ['TEST_VAR_WITH_DEFAULT']

    def test_get_database_config(self):
        """Test getting database configuration."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
                'database': {
                    'url': 'sqlite:///test.db',
                    'pool_size': 10
                }
            }
            yaml.dump(config_data, f)
            temp_config_path = f.name

        try:
            config = ConfigManager(temp_config_path)
            db_config = config.get_database_config()

            assert db_config['url'] == 'sqlite:///test.db'
            assert db_config['pool_size'] == 10
        finally:
            os.unlink(temp_config_path)

    def test_config_file_not_found(self):
        """Test error handling when config file doesn't exist."""
        with pytest.raises(FileNotFoundError):
            ConfigManager('nonexistent_config.yaml')

    def test_nested_config_access(self):
        """Test accessing deeply nested configuration."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config_data = {
                'level1': {
                    'level2': {
                        'level3': {
                            'value': 'deep_value'
                        }
                    }
                }
            }
            yaml.dump(config_data, f)
            temp_config_path = f.name

        try:
            config = ConfigManager(temp_config_path)
            assert config.get('level1.level2.level3.value') == 'deep_value'
        finally:
            os.unlink(temp_config_path)
