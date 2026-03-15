"""Structured logging system for the AI Agent platform."""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from ..config import get_config


class StructuredLogger:
    """
    Structured logger that records logs with timestamp, component name, level, and message.

    Validates requirements 15.1, 15.2, 15.6, 15.7:
    - 15.1: Records error logs with timestamp, component name, error type, error message
    - 15.2: Categorizes logs by level: debug, info, warning, error
    - 15.6: Outputs logs to file and console
    - 15.7: Supports configurable log levels
    """

    def __init__(self, component_name: str):
        """
        Initialize structured logger for a component.

        Args:
            component_name: Name of the component using this logger
        """
        self.component = component_name
        self.logger = logging.getLogger(component_name)

    def _log(
        self,
        level: str,
        message: str,
        **kwargs
    ) -> None:
        """
        Record structured log entry.

        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR)
            message: Log message
            **kwargs: Additional structured data
        """
        # Create structured log entry (Requirement 15.1)
        # Prefix custom fields to avoid conflicts with LogRecord attributes
        log_entry = {
            "custom_timestamp": datetime.now().isoformat(),
            "custom_component": self.component,
            "custom_level": level,
        }
        # Add custom kwargs with prefix
        for key, value in kwargs.items():
            log_entry[f"custom_{key}"] = value

        # Get log method based on level (Requirement 15.2)
        log_method = getattr(self.logger, level.lower())
        log_method(message, extra=log_entry)

    def debug(self, message: str, **kwargs) -> None:
        """
        Log debug message.

        Args:
            message: Debug message
            **kwargs: Additional structured data
        """
        self._log("DEBUG", message, **kwargs)

    def info(self, message: str, **kwargs) -> None:
        """
        Log info message.

        Args:
            message: Info message
            **kwargs: Additional structured data
        """
        self._log("INFO", message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """
        Log warning message.

        Args:
            message: Warning message
            **kwargs: Additional structured data
        """
        self._log("WARNING", message, **kwargs)

    def error(
        self,
        message: str,
        error: Optional[Exception] = None,
        **kwargs
    ) -> None:
        """
        Log error message with optional exception details.

        Validates requirement 15.1: Records error type and error message

        Args:
            message: Error message
            error: Optional exception object
            **kwargs: Additional structured data
        """
        error_data = {}
        if error:
            error_data = {
                "error_type": type(error).__name__,
                "error_message": str(error)
            }

        self._log("ERROR", message, **error_data, **kwargs)


def setup_logging(config: Optional[Dict[str, Any]] = None) -> None:
    """
    Setup logging system based on configuration.

    Validates requirements 15.6, 15.7:
    - 15.6: Outputs logs to file and console
    - 15.7: Supports configurable log levels

    Args:
        config: Optional logging configuration dict. If None, loads from ConfigManager
    """
    if config is None:
        config_manager = get_config()
        config = config_manager.get_logging_config()

    # Get configuration values
    log_level = config.get("level", "INFO")
    log_file = config.get("file", "./logs/app.log")
    max_bytes = config.get("max_bytes", 10485760)  # 10MB
    backup_count = config.get("backup_count", 5)
    log_format = config.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    console_output = config.get("console_output", True)
    file_output = config.get("file_output", True)

    # Create logs directory if it doesn't exist
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Configure root logger (Requirement 15.7: configurable log level)
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    root_logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(log_format)

    # Add console handler (Requirement 15.6: console output)
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # Add file handler with rotation (Requirement 15.6: file output)
    if file_output:
        from logging.handlers import RotatingFileHandler

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Log initialization
    logger = StructuredLogger("LoggingSystem")
    logger.info(
        "Logging system initialized",
        log_level=log_level,
        console_output=console_output,
        file_output=file_output,
        log_file=log_file
    )


def get_logger(component_name: str) -> StructuredLogger:
    """
    Get a structured logger for a component.
    
    Args:
        component_name: Name of the component
        
    Returns:
        StructuredLogger instance for the component
    """
    return StructuredLogger(component_name)
