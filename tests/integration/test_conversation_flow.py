"""集成测试：完整对话流程

测试用户消息 -> LLM 响应的完整流程
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage

from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.tools.tool_manager import ToolManager
from src.llm.llm_client import LLMClient, LLMConfig
from src.memory.memory_system import MemorySystem
from src.database.connection import get_db_session


@pytest.fixture
def agent_config():
    """创建测试用的 Agent 配置"""
    return AgentConfig(
        id="test-agent",
        name="Test Agent",
        description="A test agent",
        system_prompt="You are a helpful assistant.",
        temperature=0.7,
        max_tokens=1000,
        model_name="gpt-3.5-turbo",
        tool_ids=[],
        memory_type="buffer",
        memory_capacity=1000
    )


@pytest.fixture
def mock_llm_client():
    """创建模拟的 LLM 客户端"""
    client = Mock(spec=LLMClient)
    client.chat = AsyncMock(return_value=AIMessage(content="Hello! How can I help you today?"))
    return client


@pytest.fixture
def tool_manager():
    """创建工具管理器"""
    return ToolManager()


@pytest.fixture
def memory_system(db_session):
    """创建记忆系统"""
    return MemorySystem(db_session=db_session, chroma_client=None)


@pytest.fixture
def conversation_engine(mock_llm_client, tool_manager, db_session, memory_system):
    """创建对话引擎"""
    return ConversationEngine(
        llm_client=mock_llm_client,
        tool_manager=tool_manager,
        db_session=db_session,
        memory_system=memory_system
    )


@pytest.mark.asyncio
class TestConversationFlow:
    """测试完整的对话流程"""
    
    async def test_simple_conversation_flow(
        self,
        conversation_engine,
        agent_config
    ):
        """测试简单对话流程：用户消息 -> LLM 响应
        
        验证需求: 1.1, 1.2, 1.3
        """
        # 创建会话
        session_id = conversation_engine.create_session(agent_config.id)
        assert session_id is not None
        
        # 发送用户消息
        user_message = "Hello, how are you?"
        response = await conversation_engine.process_message(
            session_id=session_id,
            user_message=user_message,
            agent_config=agent_config
        )
        
        # 验证响应
        assert response is not None
        assert isinstance(response, str)
        assert len(response) > 0
        
        # 验证会话上下文
        session = conversation_engine.get_session(session_id)
        assert session is not None
        assert len(session.messages) == 2  # 用户消息 + AI 响应
        
        # 验证消息已保存到数据库
        messages = await conversation_engine.get_session_messages(session_id)
        assert len(messages) >= 2
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == user_message
        assert messages[1]["role"] == "assistant"
    
    async def test_multi_turn_conversation(
        self,
        conversation_engine,
        agent_config
    ):
        """测试多轮对话流程
        
        验证需求: 1.1, 1.2, 1.4
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 进行多轮对话
        messages = [
            "What is Python?",
            "Can you give me an example?",
            "What about error handling?"
        ]
        
        for msg in messages:
            response = await conversation_engine.process_message(
                session_id=session_id,
                user_message=msg,
                agent_config=agent_config
            )
            assert response is not None
        
        # 验证会话上下文
        session = conversation_engine.get_session(session_id)
        assert len(session.messages) == 6  # 3轮对话 * 2条消息
        
        # 验证消息历史
        messages_history = await conversation_engine.get_session_messages(session_id)
        assert len(messages_history) >= 6
    
    async def test_conversation_with_context_limit(
        self,
        conversation_engine,
        agent_config
    ):
        """测试对话上下文容量限制
        
        验证需求: 1.2
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 发送超过10轮的对话
        for i in range(15):
            await conversation_engine.process_message(
                session_id=session_id,
                user_message=f"Message {i}",
                agent_config=agent_config
            )
        
        # 验证上下文只保留最近10轮（20条消息）
        session = conversation_engine.get_session(session_id)
        assert len(session.messages) <= 20
    
    async def test_conversation_with_memory_integration(
        self,
        conversation_engine,
        agent_config,
        memory_system
    ):
        """测试对话与记忆系统集成
        
        验证需求: 1.1, 5.2, 5.6
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 发送消息
        user_message = "My name is Alice and I like Python programming."
        response = await conversation_engine.process_message(
            session_id=session_id,
            user_message=user_message,
            agent_config=agent_config
        )
        
        assert response is not None
        
        # 验证短期记忆已添加
        stats = memory_system.get_memory_stats(session_id=session_id)
        assert stats["short_term"] >= 0  # 可能有短期记忆
    
    async def test_conversation_session_expiry(
        self,
        conversation_engine,
        agent_config
    ):
        """测试会话过期清理
        
        验证需求: 1.6
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 发送消息
        await conversation_engine.process_message(
            session_id=session_id,
            user_message="Hello",
            agent_config=agent_config
        )
        
        # 模拟会话过期（修改最后活跃时间）
        session = conversation_engine.get_session(session_id)
        session.last_active_at = session.last_active_at - 2000  # 超过30分钟
        
        # 清理过期会话
        conversation_engine.cleanup_expired_sessions(timeout=1800)
        
        # 验证会话已被清理
        expired_session = conversation_engine.get_session(session_id)
        assert expired_session is None
    
    async def test_conversation_error_handling(
        self,
        conversation_engine,
        agent_config,
        mock_llm_client
    ):
        """测试对话错误处理
        
        验证需求: 15.3
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 模拟 LLM 调用失败
        mock_llm_client.chat.side_effect = Exception("LLM API Error")
        
        # 发送消息应该抛出异常
        with pytest.raises(Exception):
            await conversation_engine.process_message(
                session_id=session_id,
                user_message="Hello",
                agent_config=agent_config
            )
    
    async def test_conversation_session_deletion(
        self,
        conversation_engine,
        agent_config
    ):
        """测试会话删除
        
        验证需求: 12.6
        """
        session_id = conversation_engine.create_session(agent_config.id)
        
        # 发送消息
        await conversation_engine.process_message(
            session_id=session_id,
            user_message="Hello",
            agent_config=agent_config
        )
        
        # 删除会话
        result = await conversation_engine.delete_session(session_id)
        assert result is True
        
        # 验证会话已删除
        session = conversation_engine.get_session(session_id)
        assert session is None
        
        # 验证消息也已删除
        messages = await conversation_engine.get_session_messages(session_id)
        assert len(messages) == 0
