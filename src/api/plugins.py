"""Plugin management API routes."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from src.plugins import PluginManager, PluginMetadata
from src.tools import ToolManager
from src.config import get_config

router = APIRouter(prefix="/api/plugins", tags=["plugins"])


class PluginResponse(BaseModel):
    """Plugin response model."""
    name: str
    version: str
    description: str
    author: str
    dependencies: List[str]
    enabled: bool


class PluginActionResponse(BaseModel):
    """Plugin action response model."""
    plugin_name: str
    action: str
    status: str
    message: str


def get_plugin_manager() -> PluginManager:
    """Get plugin manager dependency."""
    config = get_config()
    plugin_config = config.get_plugin_config()
    plugin_dir = plugin_config.get("directory", "./plugins")
    
    tool_manager = ToolManager()
    return PluginManager(plugin_dir=plugin_dir, tool_manager=tool_manager)


@router.get("", response_model=List[PluginResponse])
async def list_plugins(
    manager: PluginManager = Depends(get_plugin_manager)
) -> List[PluginResponse]:
    """
    List all plugins.
    
    Requirements: 9.5, 9.10
    """
    try:
        plugins = manager.list_plugins()
        
        return [
            PluginResponse(
                name=plugin["name"],
                version=plugin["version"],
                description=plugin["description"],
                author=plugin["author"],
                dependencies=plugin["dependencies"],
                enabled=plugin["enabled"]
            )
            for plugin in plugins
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list plugins: {str(e)}")


@router.post("/{plugin_name}/enable", response_model=PluginActionResponse)
async def enable_plugin(
    plugin_name: str,
    manager: PluginManager = Depends(get_plugin_manager)
) -> PluginActionResponse:
    """
    Enable a plugin.
    
    Requirements: 9.5, 9.10
    """
    try:
        # Check if plugin exists
        if plugin_name not in manager.plugins:
            raise HTTPException(status_code=404, detail=f"Plugin {plugin_name} not found")
        
        # Enable plugin
        await manager.enable_plugin(plugin_name)
        
        return PluginActionResponse(
            plugin_name=plugin_name,
            action="enable",
            status="success",
            message=f"Plugin {plugin_name} enabled successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enable plugin: {str(e)}")


@router.post("/{plugin_name}/disable", response_model=PluginActionResponse)
async def disable_plugin(
    plugin_name: str,
    manager: PluginManager = Depends(get_plugin_manager)
) -> PluginActionResponse:
    """
    Disable a plugin.
    
    Requirements: 9.5, 9.10
    """
    try:
        # Check if plugin exists
        if plugin_name not in manager.plugins:
            raise HTTPException(status_code=404, detail=f"Plugin {plugin_name} not found")
        
        # Disable plugin
        await manager.disable_plugin(plugin_name)
        
        return PluginActionResponse(
            plugin_name=plugin_name,
            action="disable",
            status="success",
            message=f"Plugin {plugin_name} disabled successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disable plugin: {str(e)}")


@router.post("/{plugin_name}/reload", response_model=PluginActionResponse)
async def reload_plugin(
    plugin_name: str,
    manager: PluginManager = Depends(get_plugin_manager)
) -> PluginActionResponse:
    """
    Reload a plugin (hot reload).
    
    Requirements: 9.5, 9.10
    """
    try:
        # Check if plugin exists
        if plugin_name not in manager.plugins:
            raise HTTPException(status_code=404, detail=f"Plugin {plugin_name} not found")
        
        # Reload plugin
        await manager.reload_plugin(plugin_name)
        
        return PluginActionResponse(
            plugin_name=plugin_name,
            action="reload",
            status="success",
            message=f"Plugin {plugin_name} reloaded successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reload plugin: {str(e)}")
