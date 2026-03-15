"""
插件管理器单元测试
"""

import pytest
import asyncio
from pathlib import Path
import tempfile
import shutil
from unittest.mock import Mock, AsyncMock, patch

from src.plugins.plugin_manager import (
    PluginMetadata,
    Plugin,
    PluginManager
)
from src.tools.tool_manager import ToolManager, ToolDefinition


class TestPluginMetadata:
    """测试 PluginMetadata 数据类"""

    def test_plugin_metadata_creation(self):
        """测试插件元数据创建"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin",
            author="Test Author",
            dependencies=["requests"],
            entry_point="main"
        )
        
        assert metadata.name == "test_plugin"
        assert metadata.version == "1.0.0"
        assert metadata.description == "Test plugin"
        assert metadata.author == "Test Author"
        assert metadata.dependencies == ["requests"]
        assert metadata.entry_point == "main"

    def test_plugin_metadata_defaults(self):
        """测试插件元数据默认值"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        assert metadata.author == ""
        assert metadata.dependencies == []
        assert metadata.entry_point == ""


class TestPlugin:
    """测试 Plugin 基类"""

    def test_plugin_initialization(self):
        """测试插件初始化"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        class TestPlugin(Plugin):
            pass
        
        plugin = TestPlugin(metadata)
        
        assert plugin.metadata == metadata
        assert plugin.enabled is False

    @pytest.mark.asyncio
    async def test_plugin_lifecycle_hooks(self):
        """测试插件生命周期钩子"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        class TestPlugin(Plugin):
            def __init__(self, metadata):
                super().__init__(metadata)
                self.init_called = False
                self.start_called = False
                self.stop_called = False
                self.unload_called = False
            
            async def on_init(self):
                self.init_called = True
            
            async def on_start(self):
                self.start_called = True
            
            async def on_stop(self):
                self.stop_called = True
            
            async def on_unload(self):
                self.unload_called = True
        
        plugin = TestPlugin(metadata)
        
        await plugin.on_init()
        assert plugin.init_called
        
        await plugin.on_start()
        assert plugin.start_called
        
        await plugin.on_stop()
        assert plugin.stop_called
        
        await plugin.on_unload()
        assert plugin.unload_called

    def test_plugin_register_tools(self):
        """测试插件工具注册"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        class TestPlugin(Plugin):
            def register_tools(self, tool_manager):
                tool_def = ToolDefinition(
                    name="test_tool",
                    description="Test tool",
                    parameters={"type": "object", "properties": {}},
                    function=lambda: "test"
                )
                tool_manager.register_tool(tool_def)
        
        plugin = TestPlugin(metadata)
        tool_manager = ToolManager()
        
        plugin.register_tools(tool_manager)
        
        assert "test_tool" in tool_manager.tools

    def test_plugin_extend_prompts(self):
        """测试插件扩展提示词模板"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        class TestPlugin(Plugin):
            def extend_prompts(self):
                return {
                    "greeting": "Hello, {{name}}!",
                    "farewell": "Goodbye, {{name}}!"
                }
        
        plugin = TestPlugin(metadata)
        prompts = plugin.extend_prompts()
        
        assert "greeting" in prompts
        assert "farewell" in prompts
        assert prompts["greeting"] == "Hello, {{name}}!"


class TestPluginManager:
    """测试 PluginManager 类"""

    @pytest.fixture
    def temp_plugin_dir(self):
        """创建临时插件目录"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def tool_manager(self):
        """创建工具管理器实例"""
        return ToolManager()

    @pytest.fixture
    def plugin_manager(self, temp_plugin_dir, tool_manager):
        """创建插件管理器实例"""
        return PluginManager(temp_plugin_dir, tool_manager)

    def test_plugin_manager_initialization(self, plugin_manager, temp_plugin_dir):
        """测试插件管理器初始化"""
        assert plugin_manager.plugin_dir == Path(temp_plugin_dir)
        assert isinstance(plugin_manager.tool_manager, ToolManager)
        assert plugin_manager.plugins == {}
        assert plugin_manager.loaded_modules == {}
        assert plugin_manager.plugin_dir.exists()

    def create_test_plugin_file(self, plugin_dir, plugin_name, plugin_code):
        """创建测试插件文件"""
        plugin_file = Path(plugin_dir) / f"{plugin_name}.py"
        plugin_file.write_text(plugin_code)
        return plugin_file

    @pytest.mark.asyncio
    async def test_load_plugin_success(self, plugin_manager, temp_plugin_dir):
        """测试成功加载插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        
        assert "test_plugin" in plugin_manager.plugins
        assert "test_plugin" in plugin_manager.loaded_modules
        assert plugin_manager.plugins["test_plugin"].metadata.name == "test_plugin"

    @pytest.mark.asyncio
    async def test_load_plugin_file_not_found(self, plugin_manager):
        """测试加载不存在的插件文件"""
        with pytest.raises(ValueError, match="Plugin file not found"):
            await plugin_manager.load_plugin("nonexistent_plugin")

    @pytest.mark.asyncio
    async def test_load_plugin_no_plugin_class(self, plugin_manager, temp_plugin_dir):
        """测试加载没有插件类的文件"""
        plugin_code = """
# No plugin class here
def some_function():
    pass
"""
        self.create_test_plugin_file(temp_plugin_dir, "no_class", plugin_code)
        
        with pytest.raises(ValueError, match="No plugin class found"):
            await plugin_manager.load_plugin("no_class")

    @pytest.mark.asyncio
    async def test_load_plugins_multiple(self, plugin_manager, temp_plugin_dir):
        """测试加载多个插件"""
        for i in range(3):
            plugin_code = f"""
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin{i}(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin_{i}",
            version="1.0.0",
            description="Test plugin {i}"
        )
        super().__init__(metadata)
"""
            self.create_test_plugin_file(temp_plugin_dir, f"test_plugin_{i}", plugin_code)
        
        await plugin_manager.load_plugins()
        
        assert len(plugin_manager.plugins) == 3
        assert "test_plugin_0" in plugin_manager.plugins
        assert "test_plugin_1" in plugin_manager.plugins
        assert "test_plugin_2" in plugin_manager.plugins

    @pytest.mark.asyncio
    async def test_load_plugins_with_failure_isolation(self, plugin_manager, temp_plugin_dir):
        """测试插件加载失败隔离"""
        # 创建一个正常的插件
        good_plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class GoodPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="good_plugin",
            version="1.0.0",
            description="Good plugin"
        )
        super().__init__(metadata)
"""
        self.create_test_plugin_file(temp_plugin_dir, "good_plugin", good_plugin_code)
        
        # 创建一个有错误的插件
        bad_plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class BadPlugin(Plugin):
    def __init__(self):
        raise Exception("Initialization error")
"""
        self.create_test_plugin_file(temp_plugin_dir, "bad_plugin", bad_plugin_code)
        
        await plugin_manager.load_plugins()
        
        # 好的插件应该加载成功
        assert "good_plugin" in plugin_manager.plugins
        # 坏的插件应该被隔离
        assert "bad_plugin" not in plugin_manager.plugins

    @pytest.mark.asyncio
    async def test_enable_plugin(self, plugin_manager, temp_plugin_dir):
        """测试启用插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
        self.started = False
    
    async def on_start(self):
        self.started = True
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        await plugin_manager.enable_plugin("test_plugin")
        
        plugin = plugin_manager.plugins["test_plugin"]
        assert plugin.enabled is True
        assert plugin.started is True

    @pytest.mark.asyncio
    async def test_enable_plugin_not_found(self, plugin_manager):
        """测试启用不存在的插件"""
        with pytest.raises(ValueError, match="Plugin not found"):
            await plugin_manager.enable_plugin("nonexistent")

    @pytest.mark.asyncio
    async def test_disable_plugin(self, plugin_manager, temp_plugin_dir):
        """测试禁用插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
        self.stopped = False
    
    async def on_stop(self):
        self.stopped = True
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        await plugin_manager.enable_plugin("test_plugin")
        await plugin_manager.disable_plugin("test_plugin")
        
        plugin = plugin_manager.plugins["test_plugin"]
        assert plugin.enabled is False
        assert plugin.stopped is True

    @pytest.mark.asyncio
    async def test_unload_plugin(self, plugin_manager, temp_plugin_dir):
        """测试卸载插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
        self.unloaded = False
    
    async def on_unload(self):
        self.unloaded = True
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        plugin = plugin_manager.plugins["test_plugin"]
        
        await plugin_manager.unload_plugin("test_plugin")
        
        assert plugin.unloaded is True
        assert "test_plugin" not in plugin_manager.plugins
        assert "test_plugin" not in plugin_manager.loaded_modules

    @pytest.mark.asyncio
    async def test_reload_plugin(self, plugin_manager, temp_plugin_dir):
        """测试热重载插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
"""
        plugin_file = self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        await plugin_manager.enable_plugin("test_plugin")
        
        # 修改插件文件
        updated_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="2.0.0",
            description="Updated test plugin"
        )
        super().__init__(metadata)
"""
        plugin_file.write_text(updated_code)
        
        await plugin_manager.reload_plugin("test_plugin")
        
        plugin = plugin_manager.plugins["test_plugin"]
        assert plugin.metadata.version == "2.0.0"
        assert plugin.metadata.description == "Updated test plugin"
        assert plugin.enabled is True

    def test_list_plugins(self, plugin_manager):
        """测试列出所有插件"""
        # 手动添加一些插件
        for i in range(3):
            metadata = PluginMetadata(
                name=f"plugin_{i}",
                version=f"1.{i}.0",
                description=f"Plugin {i}",
                author=f"Author {i}"
            )
            
            class TestPlugin(Plugin):
                pass
            
            plugin = TestPlugin(metadata)
            plugin.enabled = (i % 2 == 0)
            plugin_manager.plugins[f"plugin_{i}"] = plugin
        
        plugins_list = plugin_manager.list_plugins()
        
        assert len(plugins_list) == 3
        assert plugins_list[0]["name"] == "plugin_0"
        assert plugins_list[0]["enabled"] is True
        assert plugins_list[1]["enabled"] is False

    def test_get_plugin(self, plugin_manager):
        """测试获取插件实例"""
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        
        class TestPlugin(Plugin):
            pass
        
        plugin = TestPlugin(metadata)
        plugin_manager.plugins["test_plugin"] = plugin
        
        retrieved_plugin = plugin_manager.get_plugin("test_plugin")
        assert retrieved_plugin == plugin
        
        nonexistent = plugin_manager.get_plugin("nonexistent")
        assert nonexistent is None

    @pytest.mark.asyncio
    async def test_plugin_with_dependencies(self, plugin_manager, temp_plugin_dir):
        """测试带依赖的插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin",
            dependencies=["json", "os"]  # 使用标准库作为依赖
        )
        super().__init__(metadata)
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        
        assert "test_plugin" in plugin_manager.plugins

    @pytest.mark.asyncio
    async def test_plugin_with_missing_dependencies(self, plugin_manager, temp_plugin_dir):
        """测试依赖缺失的插件"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin",
            dependencies=["nonexistent_package_xyz"]
        )
        super().__init__(metadata)
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        with pytest.raises(ImportError, match="Dependencies not satisfied"):
            await plugin_manager.load_plugin("test_plugin")

    @pytest.mark.asyncio
    async def test_plugin_tool_registration(self, plugin_manager, temp_plugin_dir):
        """测试插件工具注册"""
        plugin_code = """
from src.plugins.plugin_manager import Plugin, PluginMetadata
from src.tools.tool_manager import ToolDefinition

class TestPlugin(Plugin):
    def __init__(self):
        metadata = PluginMetadata(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin"
        )
        super().__init__(metadata)
    
    def register_tools(self, tool_manager):
        tool_def = ToolDefinition(
            name="plugin_tool",
            description="Tool from plugin",
            parameters={"type": "object", "properties": {}},
            function=lambda: "plugin result"
        )
        tool_manager.register_tool(tool_def)
"""
        self.create_test_plugin_file(temp_plugin_dir, "test_plugin", plugin_code)
        
        await plugin_manager.load_plugin("test_plugin")
        
        assert "plugin_tool" in plugin_manager.tool_manager.tools
