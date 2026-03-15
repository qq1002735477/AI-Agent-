"""
插件管理器模块

实现插件的动态加载、生命周期管理、依赖验证和热重载功能。
"""

import importlib
import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from pydantic import BaseModel, Field
from abc import ABC, abstractmethod

from src.tools.tool_manager import ToolManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PluginMetadata(BaseModel):
    """插件元数据"""
    name: str = Field(..., description="插件名称")
    version: str = Field(..., description="插件版本")
    description: str = Field(..., description="插件描述")
    author: str = Field(default="", description="插件作者")
    dependencies: List[str] = Field(default_factory=list, description="插件依赖的 Python 包")
    entry_point: str = Field(default="", description="插件入口点")


class Plugin(ABC):
    """插件基类
    
    所有插件必须继承此类并实现相应的生命周期钩子。
    """

    def __init__(self, metadata: PluginMetadata):
        """初始化插件
        
        Args:
            metadata: 插件元数据
        """
        self.metadata = metadata
        self.enabled = False

    async def on_init(self) -> None:
        """初始化钩子
        
        在插件加载时调用，用于初始化插件资源。
        """
        pass

    async def on_start(self) -> None:
        """启动钩子
        
        在插件启用时调用。
        """
        pass

    async def on_stop(self) -> None:
        """停止钩子
        
        在插件禁用时调用。
        """
        pass

    async def on_unload(self) -> None:
        """卸载钩子
        
        在插件卸载时调用，用于清理资源。
        """
        pass

    def register_tools(self, tool_manager: ToolManager) -> None:
        """注册工具
        
        插件可以通过此方法向工具管理器注册新工具。
        
        Args:
            tool_manager: 工具管理器实例
        """
        pass

    def extend_prompts(self) -> Dict[str, str]:
        """扩展提示词模板
        
        Returns:
            提示词模板字典，键为模板名称，值为模板内容
        """
        return {}


class PluginManager:
    """插件管理器
    
    负责插件的加载、启用、禁用、重载和生命周期管理。
    """

    def __init__(self, plugin_dir: str, tool_manager: ToolManager):
        """初始化插件管理器
        
        Args:
            plugin_dir: 插件目录路径
            tool_manager: 工具管理器实例
        """
        self.plugin_dir = Path(plugin_dir)
        self.tool_manager = tool_manager
        self.plugins: Dict[str, Plugin] = {}
        self.loaded_modules: Dict[str, Any] = {}
        self.plugin_tools: Dict[str, List[str]] = {}  # 跟踪每个插件注册的工具
        
        # 确保插件目录存在
        self.plugin_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Plugin manager initialized with directory: {self.plugin_dir}")

    async def load_plugins(self) -> None:
        """加载所有插件
        
        扫描插件目录并加载所有有效的插件。
        失败的插件会被隔离，不影响其他插件的加载。
        """
        logger.info("Loading plugins...")
        
        # 扫描插件目录
        for file_path in self.plugin_dir.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            
            plugin_name = file_path.stem
            try:
                await self.load_plugin(plugin_name)
                logger.info(f"Successfully loaded plugin: {plugin_name}")
            except Exception as e:
                logger.error(f"Failed to load plugin {plugin_name}: {e}", exc_info=True)
                # 继续加载其他插件（失败隔离）

    async def load_plugin(self, plugin_name: str) -> None:
        """加载单个插件
        
        Args:
            plugin_name: 插件名称（不含 .py 扩展名）
            
        Raises:
            ValueError: 如果插件文件不存在或插件类未找到
            ImportError: 如果插件依赖不满足
        """
        plugin_file = self.plugin_dir / f"{plugin_name}.py"
        
        if not plugin_file.exists():
            raise ValueError(f"Plugin file not found: {plugin_file}")
        
        # 动态导入模块
        spec = importlib.util.spec_from_file_location(
            f"plugins.{plugin_name}",
            plugin_file
        )
        
        if spec is None or spec.loader is None:
            raise ValueError(f"Cannot load plugin spec: {plugin_name}")
        
        module = importlib.util.module_from_spec(spec)
        sys.modules[f"plugins.{plugin_name}"] = module
        spec.loader.exec_module(module)
        
        # 查找插件类
        plugin_class = self._find_plugin_class(module)
        if not plugin_class:
            raise ValueError(f"No plugin class found in {plugin_name}")
        
        # 实例化插件
        plugin = plugin_class()
        
        if not isinstance(plugin, Plugin):
            raise ValueError(f"Plugin class must inherit from Plugin base class")
        
        # 验证依赖
        if not self._check_dependencies(plugin.metadata.dependencies):
            raise ImportError(
                f"Dependencies not satisfied for {plugin_name}: "
                f"{plugin.metadata.dependencies}"
            )
        
        # 初始化插件
        await plugin.on_init()
        
        # 记录插件注册前的工具列表
        tools_before = set(self.tool_manager.list_tools())
        
        # 注册工具
        plugin.register_tools(self.tool_manager)
        
        # 记录插件注册的工具
        tools_after = set(self.tool_manager.list_tools())
        plugin_tools = list(tools_after - tools_before)
        self.plugin_tools[plugin_name] = plugin_tools
        
        # 保存插件
        self.plugins[plugin_name] = plugin
        self.loaded_modules[plugin_name] = module
        
        logger.info(
            f"Plugin loaded: {plugin_name} v{plugin.metadata.version} "
            f"by {plugin.metadata.author}"
        )

    async def enable_plugin(self, plugin_name: str) -> None:
        """启用插件
        
        Args:
            plugin_name: 插件名称
            
        Raises:
            ValueError: 如果插件不存在
        """
        if plugin_name not in self.plugins:
            raise ValueError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        if plugin.enabled:
            logger.warning(f"Plugin {plugin_name} is already enabled")
            return
        
        await plugin.on_start()
        plugin.enabled = True
        
        logger.info(f"Plugin enabled: {plugin_name}")

    async def disable_plugin(self, plugin_name: str) -> None:
        """禁用插件
        
        Args:
            plugin_name: 插件名称
            
        Raises:
            ValueError: 如果插件不存在
        """
        if plugin_name not in self.plugins:
            raise ValueError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        if not plugin.enabled:
            logger.warning(f"Plugin {plugin_name} is already disabled")
            return
        
        await plugin.on_stop()
        plugin.enabled = False
        
        logger.info(f"Plugin disabled: {plugin_name}")

    async def unload_plugin(self, plugin_name: str) -> None:
        """卸载插件
        
        Args:
            plugin_name: 插件名称
            
        Raises:
            ValueError: 如果插件不存在
        """
        if plugin_name not in self.plugins:
            raise ValueError(f"Plugin not found: {plugin_name}")
        
        plugin = self.plugins[plugin_name]
        
        # 如果插件已启用，先禁用
        if plugin.enabled:
            await self.disable_plugin(plugin_name)
        
        # 调用卸载钩子
        await plugin.on_unload()
        
        # 卸载插件注册的工具
        self._unregister_plugin_tools(plugin_name)
        
        # 移除插件
        del self.plugins[plugin_name]
        
        # 移除模块
        if plugin_name in self.loaded_modules:
            module_name = f"plugins.{plugin_name}"
            if module_name in sys.modules:
                del sys.modules[module_name]
            del self.loaded_modules[plugin_name]
        
        logger.info(f"Plugin unloaded: {plugin_name}")

    async def reload_plugin(self, plugin_name: str) -> None:
        """热重载插件
        
        Args:
            plugin_name: 插件名称
            
        Raises:
            ValueError: 如果插件不存在
        """
        if plugin_name not in self.plugins:
            raise ValueError(f"Plugin not found: {plugin_name}")
        
        logger.info(f"Reloading plugin: {plugin_name}")
        
        # 保存启用状态
        was_enabled = self.plugins[plugin_name].enabled
        
        # 卸载插件
        await self.unload_plugin(plugin_name)
        
        # 重新加载插件
        await self.load_plugin(plugin_name)
        
        # 恢复启用状态
        if was_enabled:
            await self.enable_plugin(plugin_name)
        
        logger.info(f"Plugin reloaded: {plugin_name}")

    def list_plugins(self) -> List[Dict[str, Any]]:
        """列出所有插件
        
        Returns:
            插件信息列表
        """
        return [
            {
                "name": plugin.metadata.name,
                "version": plugin.metadata.version,
                "description": plugin.metadata.description,
                "author": plugin.metadata.author,
                "enabled": plugin.enabled,
                "dependencies": plugin.metadata.dependencies
            }
            for plugin in self.plugins.values()
        ]

    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """获取插件实例
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            插件实例，如果不存在则返回 None
        """
        return self.plugins.get(plugin_name)

    def _find_plugin_class(self, module: Any) -> Optional[type]:
        """查找插件类
        
        Args:
            module: Python 模块
            
        Returns:
            插件类，如果未找到则返回 None
        """
        for name, obj in inspect.getmembers(module):
            if (
                inspect.isclass(obj)
                and issubclass(obj, Plugin)
                and obj != Plugin
            ):
                return obj
        return None

    def _check_dependencies(self, dependencies: List[str]) -> bool:
        """检查依赖是否满足
        
        Args:
            dependencies: 依赖包列表
            
        Returns:
            如果所有依赖都满足则返回 True，否则返回 False
        """
        for dep in dependencies:
            try:
                importlib.import_module(dep)
            except ImportError:
                logger.warning(f"Dependency not found: {dep}")
                return False
        return True

    def _unregister_plugin_tools(self, plugin_name: str) -> None:
        """注销插件注册的工具
        
        Args:
            plugin_name: 插件名称
        """
        if plugin_name in self.plugin_tools:
            for tool_name in self.plugin_tools[plugin_name]:
                self.tool_manager.unregister_tool(tool_name)
                logger.debug(f"Unregistered tool: {tool_name} from plugin: {plugin_name}")
            del self.plugin_tools[plugin_name]
