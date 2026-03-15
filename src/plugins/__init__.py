"""
插件系统模块

提供插件管理和扩展功能。
"""

from src.plugins.plugin_manager import (
    PluginMetadata,
    Plugin,
    PluginManager
)

__all__ = [
    "PluginMetadata",
    "Plugin",
    "PluginManager"
]
