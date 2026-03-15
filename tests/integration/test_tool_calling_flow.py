"""集成测试：工具调用流程

测试 LLM 请求工具 -> 工具执行 -> LLM 生成响应的完整流程
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig
from src.tools.tool_manager import ToolManager, ToolDefinition
from src.llm.llm_client import LLMClient
from src.memory.memory_system import MemorySystem


def calculator_tool(a: int, b: int, operation: str = "add") -> int:
    """简单的计算器工具"""
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        return a // b if b != 0 else 0
    return 0


def weather_tool(city: str) -> str:
    """模拟天气查询工具"""
    return f"The weather in {city} is sunny with 25°C"


async def async_search_tool(query: str) -> str:
    """异步搜索工具"""
    await asyncio.sleep(0.1)  # 模拟异步操作
    return f"Search results for: {query}"


@pytest.fixture
def tool_manager_with_tools():
    """创建包含测试工具的工具管理器"""
    manager = ToolManager()
    
    # 注册计算器工具
    calculator_def = ToolDefinition(
        name="calculator",
        description="Perform basic arithmetic operations",
        parameters={
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "b": {"type": "integer"},
                "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]}
            },
            "required": ["a", "b"]
        },
        function=calculator_tool,
        timeout=10
    )
    manager.register_tool(calculator_def)
    
    # 注册天气工具
    weather_def = ToolDefinition(
        name="weather",
        description="Get weather information for a city",
        parameters={
            "type": "object",
            "properties": {
                "city": {"type": "string"}
            },
            "required": ["city"]
        },
        function=weather_tool,
        timeout=10
    )
    manager.register_tool(weather_def)
    
    # 注册异步搜索工具
    search_def = ToolDefinition(
        name="search",
        description="Search for information",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"}
            },
            "required": ["query"]
        },
        function=async_search_tool,
        timeout=10
    )
    manager.register_tool(search_def)
    
    return manager


@pytest.fixture
def agent_config_with_tools():
    """创建配置了工具的 Agent"""
    return AgentConfig(
        id="tool-agent",
        name="Tool Agent",
        description="An agent with tool capabilities",
        system_prompt="You are a helpful assistant with access to tools.",
        temperature=0.7,
        max_tokens=1000,
        model_name="gpt-3.5-turbo",
        tool_ids=["calculator", "weather", "search"],
        memory_type="buffer",
        memory_capacity=1000
    )


@pytest.fixture
def mock_llm_with_tool_calls():
    """创建模拟的 LLM 客户端，支持工具调用"""
    client = Mock(spec=LLMClient)
    
    # 第一次调用返回工具调用请求
    tool_call_response = AIMessage(
        content="",
        tool_calls=[
            {
                "id": "call_1",
                "name": "calculator",
                "args": {"a": 10, "b": 5, "operation": "add"}
            }
        ]
    )
    
    # 第二次调用返回最终响应
    final_response = AIMessage(content="The result is 15.")
    
    client.chat = AsyncMock(side_effect=[tool_call_response, final_response])
    return client


@pytest.mark.asyncio
class TestToolCallingFlow:
    """测试工具调用流程"""
    
    async def test_simple_tool_execution(
        self,
        tool_manager_with_tools
    ):
        """测试简单工具执行
        
        验证需求: 3.1, 3.5
        """
        # 执行计算器工具
        result = await tool_manager_with_tools.execute_tool(
            tool_name="calculator",
            parameters={"a": 10, "b": 5, "operation": "add"}
        )
        
        assert result == 15
    
    async def test_tool_parameter_validation(
        self,
        tool_manager_with_tools
    ):
        """测试工具参数验证
        
        验证需求: 3.4
        """
        # 缺少必需参数应该抛出异常
        with pytest.raises(ValueError, match="Missing required parameter"):
            await tool_manager_with_tools.execute_tool(
                tool_name="calculator",
                parameters={"a": 10}  # 缺少参数 b
            )
    
    async def test_tool_not_found(
        self,
        tool_manager_with_tools
    ):
        """测试工具不存在的情况
        
        验证需求: 3.7
        """
        with pytest.raises(ValueError, match="Tool .* not found"):
            await tool_manager_with_tools.execute_tool(
                tool_name="nonexistent_tool",
                parameters={}
            )
    
    async def test_tool_timeout(
        self,
        tool_manager_with_tools
    ):
        """测试工具执行超时
        
        验证需求: 15.4
        """
        # 注册一个会超时的工具
        async def slow_tool():
            await asyncio.sleep(5)
            return "done"
        
        slow_def = ToolDefinition(
            name="slow_tool",
            description="A slow tool",
            parameters={"type": "object", "properties": {}},
            function=slow_tool,
            timeout=1  # 1秒超时
        )
        tool_manager_with_tools.register_tool(slow_def)
        
        # 执行应该超时
        with pytest.raises(TimeoutError):
            await tool_manager_with_tools.execute_tool(
                tool_name="slow_tool",
                parameters={}
            )
    
    async def test_async_tool_execution(
        self,
        tool_manager_with_tools
    ):
        """测试异步工具执行
        
        验证需求: 3.5
        """
        result = await tool_manager_with_tools.execute_tool(
            tool_name="search",
            parameters={"query": "Python programming"}
        )
        
        assert "Search results for: Python programming" in result
    
    async def test_complete_tool_calling_flow(
        self,
        db_session,
        tool_manager_with_tools,
        agent_config_with_tools,
        mock_llm_with_tool_calls,
        memory_system
    ):
        """测试完整的工具调用流程：LLM 请求工具 -> 工具执行 -> LLM 生成响应
        
        验证需求: 3.2, 3.3, 3.6
        """
        # 创建对话引擎
        engine = ConversationEngine(
            llm_client=mock_llm_with_tool_calls,
            tool_manager=tool_manager_with_tools,
            db_session=db_session,
            memory_system=memory_system
        )
        
        # 创建会话
        session_id = engine.create_session(agent_config_with_tools.id)
        
        # 发送需要工具的消息
        response = await engine.process_message(
            session_id=session_id,
            user_message="What is 10 + 5?",
            agent_config=agent_config_with_tools
        )
        
        # 验证响应
        assert response is not None
        assert "15" in response or "result" in response.lower()
        
        # 验证 LLM 被调用了两次（一次工具调用，一次最终响应）
        assert mock_llm_with_tool_calls.chat.call_count == 2
    
    async def test_tool_execution_error_handling(
        self,
        db_session,
        tool_manager_with_tools,
        agent_config_with_tools,
        memory_system
    ):
        """测试工具执行失败的错误处理
        
        验证需求: 3.7
        """
        # 注册一个会失败的工具
        def failing_tool():
            raise Exception("Tool execution failed")
        
        failing_def = ToolDefinition(
            name="failing_tool",
            description="A tool that fails",
            parameters={"type": "object", "properties": {}},
            function=failing_tool,
            timeout=10
        )
        tool_manager_with_tools.register_tool(failing_def)
        
        # 执行工具应该抛出异常
        with pytest.raises(Exception, match="Tool execution failed"):
            await tool_manager_with_tools.execute_tool(
                tool_name="failing_tool",
                parameters={}
            )
    
    async def test_multiple_tool_calls(
        self,
        tool_manager_with_tools
    ):
        """测试多个工具调用
        
        验证需求: 3.2, 3.5
        """
        # 执行多个工具
        calc_result = await tool_manager_with_tools.execute_tool(
            tool_name="calculator",
            parameters={"a": 10, "b": 5, "operation": "multiply"}
        )
        
        weather_result = await tool_manager_with_tools.execute_tool(
            tool_name="weather",
            parameters={"city": "Beijing"}
        )
        
        search_result = await tool_manager_with_tools.execute_tool(
            tool_name="search",
            parameters={"query": "AI agents"}
        )
        
        assert calc_result == 50
        assert "Beijing" in weather_result
        assert "AI agents" in search_result
    
    async def test_tool_list_and_get(
        self,
        tool_manager_with_tools
    ):
        """测试工具列表和获取
        
        验证需求: 3.1
        """
        # 列出所有工具
        tools = tool_manager_with_tools.list_tools()
        assert "calculator" in tools
        assert "weather" in tools
        assert "search" in tools
        
        # 获取工具定义
        calc_def = tool_manager_with_tools.get_tool_definition("calculator")
        assert calc_def is not None
        assert calc_def.name == "calculator"
        assert calc_def.timeout == 10
