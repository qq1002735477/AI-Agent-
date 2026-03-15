"""对话引擎单元测试"""

import pytest
import time
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from src.conversation.conversation_engine import ConversationEngine, SessionContext
from src.llm.llm_client import LLMClient, LLMConfig
from src.agent.agent_config import AgentConfig
from src.tools.tool_manager import ToolManager
from src.database.models import SessionModel, MessageModel


@pytest.fixture
def mock_db_session():
    """模拟数据库会话"""
    session = Mock()
    session.add = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.query = Mock()
    return session


@pytest.fixture
def mock_llm_client():
    """模拟 LLM 客户端"""
    client = Mock(spec=LLMClient)
    client.chat = AsyncMock()
    return client


@pytest.fixture
def mock_tool_manager():
    """模拟工具管理器"""
    manager = Mock(spec=ToolManager)
    manager.get_tools_for_agent = Mock(return_value=[])
    manager.execute_tool = AsyncMock()
    return manager


@pytest.fixture
def mock_memory_system():
    """模拟记忆系统"""
    memory = Mock()
    memory.retrieve_relevant_memories = AsyncMock(return_value=[])
    memory.add_short_term_memory = AsyncMock()
    return memory


@pytest.fixture
def agent_config():
    """测试用 Agent 配置"""
    return AgentConfig(
        id="test-agent",
        name="Test Agent",
        system_prompt="You are a helpful assistant.",
        temperature=0.7,
        max_tokens=2000,
        model_name="gpt-3.5-turbo",
        tool_ids=[]
    )


@pytest.fixture
def conversation_engine(mock_llm_client, mock_tool_manager, mock_db_session):
    """创建对话引擎实例"""
    return ConversationEngine(
        llm_client=mock_llm_client,
        tool_manager=mock_tool_manager,
        db_session=mock_db_session
    )


class TestSessionContext:
    """测试 SessionContext 数据类"""
    
    def test_session_context_creation(self):
        """测试会话上下文创建"""
        current_time = time.time()
        context = SessionContext(
            session_id="test-session",
            agent_id="test-agent",
            created_at=current_time,
            last_active_at=current_time
        )
        
        assert context.session_id == "test-session"
        assert context.agent_id == "test-agent"
        assert context.messages == []
        assert context.metadata == {}
        assert context.max_history == 10
    
    def test_session_context_with_messages(self):
        """测试带消息的会话上下文"""
        current_time = time.time()
        messages = [
            HumanMessage(content="Hello"),
            AIMessage(content="Hi there!")
        ]
        
        context = SessionContext(
            session_id="test-session",
            agent_id="test-agent",
            messages=messages,
            created_at=current_time,
            last_active_at=current_time
        )
        
        assert len(context.messages) == 2
        assert context.messages[0].content == "Hello"
        assert context.messages[1].content == "Hi there!"


class TestConversationEngine:
    """测试 ConversationEngine 类"""
    
    def test_engine_initialization(self, conversation_engine):
        """测试对话引擎初始化"""
        assert conversation_engine.sessions == {}
        assert conversation_engine.session_timeout == 1800
    
    def test_create_session(self, conversation_engine, mock_db_session):
        """测试创建会话"""
        session_id = conversation_engine.create_session("test-agent")
        
        assert session_id is not None
        assert session_id in conversation_engine.sessions
        assert conversation_engine.sessions[session_id].agent_id == "test-agent"
        
        # 验证数据库调用
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()
    
    def test_get_session(self, conversation_engine):
        """测试获取会话"""
        session_id = conversation_engine.create_session("test-agent")
        session = conversation_engine.get_session(session_id)
        
        assert session is not None
        assert session.session_id == session_id
        assert session.agent_id == "test-agent"
    
    def test_get_nonexistent_session(self, conversation_engine):
        """测试获取不存在的会话"""
        session = conversation_engine.get_session("nonexistent")
        assert session is None
    
    @pytest.mark.asyncio
    async def test_process_message_basic(
        self,
        conversation_engine,
        mock_llm_client,
        agent_config,
        mock_db_session
    ):
        """测试基本消息处理"""
        # 设置 LLM 响应
        mock_response = AIMessage(content="Hello! How can I help you?")
        mock_llm_client.chat.return_value = mock_response
        
        # 创建会话
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 处理消息
        response = await conversation_engine.process_message(
            session_id=session_id,
            user_message="Hello",
            agent_config=agent_config
        )
        
        assert response == "Hello! How can I help you?"
        
        # 验证会话状态
        session = conversation_engine.get_session(session_id)
        assert len(session.messages) == 2  # 用户消息 + AI 响应
        
        # 验证 LLM 调用
        mock_llm_client.chat.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_message_with_memory(
        self,
        mock_llm_client,
        mock_tool_manager,
        mock_db_session,
        mock_memory_system,
        agent_config
    ):
        """测试带记忆系统的消息处理"""
        # 创建带记忆系统的引擎
        engine = ConversationEngine(
            llm_client=mock_llm_client,
            tool_manager=mock_tool_manager,
            db_session=mock_db_session,
            memory_system=mock_memory_system
        )
        
        # 设置记忆检索结果
        mock_memory = Mock()
        mock_memory.content = "User prefers concise answers"
        mock_memory_system.retrieve_relevant_memories.return_value = [mock_memory]
        
        # 设置 LLM 响应
        mock_response = AIMessage(content="Sure!")
        mock_llm_client.chat.return_value = mock_response
        
        # 创建会话并处理消息
        session_id = engine.create_session(agent_config.id)
        await engine.process_message(
            session_id=session_id,
            user_message="Hello",
            agent_config=agent_config
        )
        
        # 验证记忆系统调用
        mock_memory_system.retrieve_relevant_memories.assert_called_once()
        mock_memory_system.add_short_term_memory.assert_called()
    
    @pytest.mark.asyncio
    async def test_process_message_with_tools(
        self,
        conversation_engine,
        mock_llm_client,
        mock_tool_manager,
        agent_config
    ):
        """测试带工具调用的消息处理"""
        # 修改 agent 配置以包含工具
        agent_config.tool_ids = ["calculator"]
        
        # 设置工具
        mock_tool = Mock()
        mock_tool_manager.get_tools_for_agent.return_value = [mock_tool]
        mock_tool_manager.execute_tool.return_value = "42"
        
        # 第一次 LLM 调用返回工具调用
        tool_call_response = AIMessage(
            content="",
            tool_calls=[{
                "id": "call_123",
                "name": "calculator",
                "args": {"expression": "6*7"}
            }]
        )
        
        # 第二次 LLM 调用返回最终响应
        final_response = AIMessage(content="The answer is 42")
        
        mock_llm_client.chat.side_effect = [tool_call_response, final_response]
        
        # 创建会话并处理消息
        session_id = conversation_engine.create_session(agent_config.id)
        response = await conversation_engine.process_message(
            session_id=session_id,
            user_message="What is 6 times 7?",
            agent_config=agent_config
        )
        
        assert response == "The answer is 42"
        
        # 验证工具执行
        mock_tool_manager.execute_tool.assert_called_once_with(
            tool_name="calculator",
            parameters={"expression": "6*7"}
        )
        
        # 验证 LLM 被调用两次
        assert mock_llm_client.chat.call_count == 2
    
    def test_trim_message_history(self, conversation_engine):
        """测试消息历史修剪"""
        session_id = conversation_engine.create_session("test-agent")
        session = conversation_engine.get_session(session_id)
        
        # 添加超过限制的消息（10轮 = 20条消息）
        # 添加25条消息：0-24
        for i in range(25):
            if i % 2 == 0:
                session.messages.append(HumanMessage(content=f"Message {i}"))
            else:
                session.messages.append(AIMessage(content=f"Response {i}"))
        
        # 修剪历史
        conversation_engine._trim_message_history(session)
        
        # 验证只保留最近10轮（20条消息）
        assert len(session.messages) == 20
        # 25条消息，删除前5条，保留索引5-24
        # 索引5是Response 5（因为0是Message, 1是Response, ...）
        assert session.messages[0].content == "Response 5"
        assert session.messages[-1].content == "Message 24"
    
    def test_cleanup_expired_sessions(self, conversation_engine):
        """测试清理过期会话"""
        # 创建多个会话
        session1_id = conversation_engine.create_session("agent1")
        session2_id = conversation_engine.create_session("agent2")
        session3_id = conversation_engine.create_session("agent3")
        
        # 修改会话活跃时间
        current_time = time.time()
        conversation_engine.sessions[session1_id].last_active_at = current_time - 2000  # 过期
        conversation_engine.sessions[session2_id].last_active_at = current_time - 1000  # 未过期
        conversation_engine.sessions[session3_id].last_active_at = current_time - 3000  # 过期
        
        # 清理过期会话（超时时间1800秒）
        conversation_engine.cleanup_expired_sessions()
        
        # 验证只有未过期的会话保留
        assert session1_id not in conversation_engine.sessions
        assert session2_id in conversation_engine.sessions
        assert session3_id not in conversation_engine.sessions
    
    def test_cleanup_expired_sessions_custom_timeout(self, conversation_engine):
        """测试使用自定义超时时间清理会话"""
        session_id = conversation_engine.create_session("agent1")
        
        # 设置会话活跃时间
        current_time = time.time()
        conversation_engine.sessions[session_id].last_active_at = current_time - 100
        
        # 使用短超时时间清理
        conversation_engine.cleanup_expired_sessions(timeout=50)
        
        # 验证会话被清理
        assert session_id not in conversation_engine.sessions
    
    @pytest.mark.asyncio
    async def test_get_session_messages(
        self,
        conversation_engine,
        mock_db_session
    ):
        """测试获取会话消息历史"""
        # 模拟数据库查询结果
        mock_message1 = Mock()
        mock_message1.id = "msg1"
        mock_message1.role = "user"
        mock_message1.content = "Hello"
        mock_message1.created_at = Mock()
        mock_message1.created_at.timestamp.return_value = 1234567890.0
        
        mock_message2 = Mock()
        mock_message2.id = "msg2"
        mock_message2.role = "assistant"
        mock_message2.content = "Hi there!"
        mock_message2.created_at = Mock()
        mock_message2.created_at.timestamp.return_value = 1234567891.0
        
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = [mock_message1, mock_message2]
        
        mock_db_session.query.return_value = mock_query
        
        # 获取消息
        messages = await conversation_engine.get_session_messages("test-session")
        
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Hello"
        assert messages[1]["role"] == "assistant"
        assert messages[1]["content"] == "Hi there!"
    
    @pytest.mark.asyncio
    async def test_delete_session(
        self,
        conversation_engine,
        mock_db_session
    ):
        """测试删除会话"""
        # 创建会话
        session_id = conversation_engine.create_session("test-agent")
        
        # 模拟数据库查询
        mock_session_model = Mock()
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = mock_session_model
        mock_query.delete.return_value = None
        
        mock_db_session.query.return_value = mock_query
        
        # 删除会话
        result = await conversation_engine.delete_session(session_id)
        
        assert result is True
        assert session_id not in conversation_engine.sessions
        
        # 验证数据库操作
        mock_db_session.delete.assert_called_once_with(mock_session_model)
        mock_db_session.commit.assert_called()
    
    def test_build_message_list_basic(self, conversation_engine, agent_config):
        """测试构建基本消息列表"""
        session_messages = [
            HumanMessage(content="Hello"),
            AIMessage(content="Hi!")
        ]
        
        messages = conversation_engine._build_message_list(
            agent_config=agent_config,
            session_messages=session_messages,
            relevant_memories=[]
        )
        
        # 应该包含系统消息 + 会话消息
        assert len(messages) == 3
        assert isinstance(messages[0], SystemMessage)
        assert messages[0].content == agent_config.system_prompt
        assert messages[1].content == "Hello"
        assert messages[2].content == "Hi!"
    
    def test_build_message_list_with_memories(
        self,
        conversation_engine,
        agent_config
    ):
        """测试构建带记忆的消息列表"""
        session_messages = [HumanMessage(content="Hello")]
        
        mock_memory = Mock()
        mock_memory.content = "User likes jokes"
        relevant_memories = [mock_memory]
        
        messages = conversation_engine._build_message_list(
            agent_config=agent_config,
            session_messages=session_messages,
            relevant_memories=relevant_memories
        )
        
        # 系统消息应该包含记忆内容
        assert isinstance(messages[0], SystemMessage)
        assert "User likes jokes" in messages[0].content
        assert agent_config.system_prompt in messages[0].content


class TestSessionContextCapacity:
    """测试会话上下文容量限制"""
    
    def test_max_history_limit(self, conversation_engine):
        """测试最大历史记录限制"""
        session_id = conversation_engine.create_session("test-agent")
        session = conversation_engine.get_session(session_id)
        
        # 默认应该是10轮
        assert session.max_history == 10
    
    def test_message_trimming_preserves_recent(self, conversation_engine):
        """测试消息修剪保留最近的消息"""
        session_id = conversation_engine.create_session("test-agent")
        session = conversation_engine.get_session(session_id)
        
        # 添加15轮对话（30条消息）
        for i in range(15):
            session.messages.append(HumanMessage(content=f"User {i}"))
            session.messages.append(AIMessage(content=f"AI {i}"))
        
        # 修剪
        conversation_engine._trim_message_history(session)
        
        # 应该保留最近10轮（20条消息）
        assert len(session.messages) == 20
        # 第一条消息应该是第5轮的用户消息
        assert session.messages[0].content == "User 5"
        # 最后一条消息应该是第14轮的AI响应
        assert session.messages[-1].content == "AI 14"


class TestSessionTimeout:
    """测试会话超时"""
    
    def test_default_timeout(self, conversation_engine):
        """测试默认超时时间"""
        assert conversation_engine.session_timeout == 1800  # 30分钟
    
    def test_session_expiration(self, conversation_engine):
        """测试会话过期"""
        session_id = conversation_engine.create_session("test-agent")
        session = conversation_engine.get_session(session_id)
        
        # 设置会话为过期状态
        session.last_active_at = time.time() - 2000
        
        # 清理过期会话
        conversation_engine.cleanup_expired_sessions()
        
        # 验证会话已被清理
        assert conversation_engine.get_session(session_id) is None
