"""
工具管理器单元测试
"""

import pytest
import asyncio
from src.tools.tool_manager import ToolDefinition, ToolManager


# 测试用的工具函数
def sync_add(a: int, b: int) -> int:
    """同步加法工具"""
    return a + b


async def async_multiply(a: int, b: int) -> int:
    """异步乘法工具"""
    await asyncio.sleep(0.1)
    return a * b


def slow_function(duration: int) -> str:
    """慢速函数，用于测试超时"""
    import time
    time.sleep(duration)
    return "completed"


async def async_slow_function(duration: int) -> str:
    """异步慢速函数，用于测试超时"""
    await asyncio.sleep(duration)
    return "completed"


class TestToolDefinition:
    """测试 ToolDefinition 数据类"""
    
    def test_tool_definition_creation(self):
        """测试创建工具定义"""
        tool_def = ToolDefinition(
            name="test_tool",
            description="A test tool",
            parameters={
                "type": "object",
                "properties": {
                    "param1": {"type": "string"}
                },
                "required": ["param1"]
            },
            function=sync_add,
            timeout=30
        )
        
        assert tool_def.name == "test_tool"
        assert tool_def.description == "A test tool"
        assert tool_def.timeout == 30
        assert callable(tool_def.function)
    
    def test_tool_definition_default_timeout(self):
        """测试工具定义的默认超时时间"""
        tool_def = ToolDefinition(
            name="test_tool",
            description="A test tool",
            parameters={},
            function=sync_add
        )
        
        assert tool_def.timeout == 30


class TestToolManager:
    """测试 ToolManager 类"""
    
    @pytest.fixture
    def tool_manager(self):
        """创建工具管理器实例"""
        return ToolManager()
    
    @pytest.fixture
    def sample_tool_def(self):
        """创建示例工具定义"""
        return ToolDefinition(
            name="add",
            description="Add two numbers",
            parameters={
                "type": "object",
                "properties": {
                    "a": {"type": "integer"},
                    "b": {"type": "integer"}
                },
                "required": ["a", "b"]
            },
            function=sync_add,
            timeout=10
        )
    
    def test_register_tool(self, tool_manager, sample_tool_def):
        """测试注册工具"""
        tool_manager.register_tool(sample_tool_def)
        
        assert "add" in tool_manager.tools
        assert "add" in tool_manager.langchain_tools
        assert tool_manager.tools["add"] == sample_tool_def
    
    def test_register_duplicate_tool_raises_error(self, tool_manager, sample_tool_def):
        """测试注册重复工具名称应该抛出错误"""
        tool_manager.register_tool(sample_tool_def)
        
        with pytest.raises(ValueError, match="already registered"):
            tool_manager.register_tool(sample_tool_def)
    
    def test_get_tools_for_agent(self, tool_manager, sample_tool_def):
        """测试获取 Agent 可用的工具列表"""
        tool_manager.register_tool(sample_tool_def)
        
        tools = tool_manager.get_tools_for_agent(["add"])
        
        assert len(tools) == 1
        assert tools[0].name == "add"
    
    def test_get_tools_for_agent_filters_nonexistent(self, tool_manager, sample_tool_def):
        """测试获取工具列表时过滤不存在的工具"""
        tool_manager.register_tool(sample_tool_def)
        
        tools = tool_manager.get_tools_for_agent(["add", "nonexistent"])
        
        assert len(tools) == 1
        assert tools[0].name == "add"
    
    @pytest.mark.asyncio
    async def test_execute_tool_sync_function(self, tool_manager, sample_tool_def):
        """测试执行同步工具函数"""
        tool_manager.register_tool(sample_tool_def)
        
        result = await tool_manager.execute_tool("add", {"a": 2, "b": 3})
        
        assert result == 5
    
    @pytest.mark.asyncio
    async def test_execute_tool_async_function(self, tool_manager):
        """测试执行异步工具函数"""
        async_tool_def = ToolDefinition(
            name="multiply",
            description="Multiply two numbers",
            parameters={
                "type": "object",
                "properties": {
                    "a": {"type": "integer"},
                    "b": {"type": "integer"}
                },
                "required": ["a", "b"]
            },
            function=async_multiply,
            timeout=10
        )
        tool_manager.register_tool(async_tool_def)
        
        result = await tool_manager.execute_tool("multiply", {"a": 3, "b": 4})
        
        assert result == 12
    
    @pytest.mark.asyncio
    async def test_execute_nonexistent_tool_raises_error(self, tool_manager):
        """测试执行不存在的工具应该抛出错误"""
        with pytest.raises(ValueError, match="not found"):
            await tool_manager.execute_tool("nonexistent", {})
    
    @pytest.mark.asyncio
    async def test_execute_tool_missing_required_parameter(self, tool_manager, sample_tool_def):
        """测试执行工具时缺少必需参数应该抛出错误"""
        tool_manager.register_tool(sample_tool_def)
        
        with pytest.raises(ValueError, match="Missing required parameter"):
            await tool_manager.execute_tool("add", {"a": 2})
    
    @pytest.mark.asyncio
    async def test_execute_tool_timeout_sync(self, tool_manager):
        """测试同步工具执行超时"""
        slow_tool_def = ToolDefinition(
            name="slow",
            description="A slow tool",
            parameters={
                "type": "object",
                "properties": {
                    "duration": {"type": "integer"}
                },
                "required": ["duration"]
            },
            function=slow_function,
            timeout=1
        )
        tool_manager.register_tool(slow_tool_def)
        
        with pytest.raises(TimeoutError, match="timeout"):
            await tool_manager.execute_tool("slow", {"duration": 3})
    
    @pytest.mark.asyncio
    async def test_execute_tool_timeout_async(self, tool_manager):
        """测试异步工具执行超时"""
        async_slow_tool_def = ToolDefinition(
            name="async_slow",
            description="An async slow tool",
            parameters={
                "type": "object",
                "properties": {
                    "duration": {"type": "integer"}
                },
                "required": ["duration"]
            },
            function=async_slow_function,
            timeout=1
        )
        tool_manager.register_tool(async_slow_tool_def)
        
        with pytest.raises(TimeoutError, match="timeout"):
            await tool_manager.execute_tool("async_slow", {"duration": 3})
    
    def test_list_tools(self, tool_manager, sample_tool_def):
        """测试列出所有工具"""
        tool_manager.register_tool(sample_tool_def)
        
        another_tool_def = ToolDefinition(
            name="subtract",
            description="Subtract two numbers",
            parameters={},
            function=lambda a, b: a - b
        )
        tool_manager.register_tool(another_tool_def)
        
        tools = tool_manager.list_tools()
        
        assert len(tools) == 2
        assert "add" in tools
        assert "subtract" in tools
    
    def test_get_tool_definition(self, tool_manager, sample_tool_def):
        """测试获取工具定义"""
        tool_manager.register_tool(sample_tool_def)
        
        retrieved_def = tool_manager.get_tool_definition("add")
        
        assert retrieved_def == sample_tool_def
    
    def test_get_nonexistent_tool_definition(self, tool_manager):
        """测试获取不存在的工具定义返回 None"""
        result = tool_manager.get_tool_definition("nonexistent")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_execute_tool_with_function_error(self, tool_manager):
        """测试工具函数执行错误的处理"""
        def error_function(x: int) -> int:
            raise RuntimeError("Tool execution failed")
        
        error_tool_def = ToolDefinition(
            name="error_tool",
            description="A tool that raises an error",
            parameters={
                "type": "object",
                "properties": {
                    "x": {"type": "integer"}
                },
                "required": ["x"]
            },
            function=error_function,
            timeout=10
        )
        tool_manager.register_tool(error_tool_def)
        
        with pytest.raises(RuntimeError, match="Tool execution failed"):
            await tool_manager.execute_tool("error_tool", {"x": 1})
