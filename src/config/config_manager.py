"""Configuration manager for loading and managing application settings."""

import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv


class ConfigManager:
    """Manages application configuration from YAML files and environment variables."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager.

        Args:
            config_path: Path to YAML configuration file. Defaults to config/config.yaml
        """
        # Load environment variables from .env file
        load_dotenv()

        # Set default config path
        if config_path is None:
            config_path = "config/config.yaml"

        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            raw_config = yaml.safe_load(f)

        # Resolve environment variables in config
        self._config = self._resolve_env_vars(raw_config)

    def _resolve_env_vars(self, config: Any) -> Any:
        """
        Recursively resolve environment variables in configuration.

        Supports syntax: ${VAR_NAME:default_value}

        Args:
            config: Configuration value (can be dict, list, str, etc.)

        Returns:
            Configuration with resolved environment variables
        """
        if isinstance(config, dict):
            return {key: self._resolve_env_vars(value) for key, value in config.items()}
        elif isinstance(config, list):
            return [self._resolve_env_vars(item) for item in config]
        elif isinstance(config, str):
            return self._resolve_env_var_string(config)
        else:
            return config

    def _resolve_env_var_string(self, value: str) -> str:
        """
        Resolve environment variable in a string.

        Args:
            value: String that may contain ${VAR_NAME:default_value}

        Returns:
            String with resolved environment variable
        """
        # Pattern: ${VAR_NAME:default_value} or ${VAR_NAME}
        pattern = r"\$\{([^:}]+)(?::([^}]*))?\}"

        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ""
            return os.getenv(var_name, default_value)

        return re.sub(pattern, replacer, value)

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.

        Supports nested keys using dot notation (e.g., "database.url")

        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split(".")
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration."""
        return self.get("database", {})

    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration."""
        return self.get("llm", {})

    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.get("logging", {})

    def get_vector_store_config(self) -> Dict[str, Any]:
        """Get vector store configuration."""
        return self.get("vector_store", {})

    def get_session_config(self) -> Dict[str, Any]:
        """Get session configuration."""
        return self.get("session", {})

    def get_memory_config(self) -> Dict[str, Any]:
        """Get memory configuration."""
        return self.get("memory", {})

    def get_tool_config(self) -> Dict[str, Any]:
        """Get tool configuration."""
        return self.get("tool", {})

    def get_plugin_config(self) -> Dict[str, Any]:
        """Get plugin configuration."""
        return self.get("plugins", {})

    def get_app_config(self) -> Dict[str, Any]:
        """Get application configuration."""
        return self.get("app", {})

    def reload(self) -> None:
        """Reload configuration from file."""
        self._load_config()


# Global configuration instance
_config_instance: Optional[ConfigManager] = None


def get_config(config_path: Optional[str] = None) -> ConfigManager:
    """
    Get global configuration instance.

    Args:
        config_path: Path to configuration file (only used on first call)

    Returns:
        ConfigManager instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigManager(config_path)
    return _config_instance
