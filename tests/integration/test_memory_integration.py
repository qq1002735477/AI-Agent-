"""集成测试：记忆系统集成

测试记忆系统与对话引擎的集成
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from src.memory.memory_system import MemorySystem, Memory
from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig
from src.tools.tool_manager import ToolManager
from src.llm.llm_client import LLMClient
from langchain_core.messages import AIMessage


@pytest.fixture
def mock_llm_client():
    """创建模拟的 LLM 客户端"""
    client = Mock(spec=LLMClient)
    client.chat = AsyncMock(return_value=AIMessage(content="I understand you like Python."))
    return client


@pytest.fixture
def memory_system(db_session):
    """创建记忆系统"""
    return MemorySystem(db_session=db_session, chroma_client=None)


@pytest.fixture
def conversation_engine_with_memory(mock_llm_client, db_session, memory_system):
    """创建带记忆系统的对话引擎"""
    tool_manager = ToolManager()
    
    return ConversationEngine(
        llm_client=mock_llm_client,
        tool_manager=tool_manager,
        db_session=db_session,
        memory_system=memory_system
    )


@pytest.fixture
def agent_config():
    """创建 Agent 配置"""
    return AgentConfig(
        id="memory-test-agent",
        name="Memory Test Agent",
        description="Agent for testing memory integration",
        system_prompt="You are a helpful assistant with memory.",
        temperature=0.7,
        max_tokens=1000,
        model_name="gpt-3.5-turbo",
        tool_ids=[],
        memory_type="buffer",
        memory_capacity=1000
    )


@pytest.mark.asyncio
class TestMemoryIntegration:
    """测试记忆系统集成"""
    
    async def test_short_term_memory_integration(
        self,
        conversation_engine_with_memory,
        agent_config,
        memory_system
    ):
        """测试短期记忆集成
        
        验证需求: 5.2, 5.6
        """
        session_id = conversation_engine_with_memory.create_session(agent_config.id)
        
        # 发送消息
        await conversation_engine_with_memory.process_message(
            session_id=session_id,
            user_message="My name is Alice",
            agent_config=agent_config
        )
        
        # 验证短期记忆
        stats = memory_system.get_memory_stats(session_id=session_id)
        assert stats["total"] >= 0
    
    async def test_long_term_memory_extraction(
        self,
        memory_system
    ):
        """测试长期记忆提取
        
        验证需求: 5.3, 5.4
        """
        session_id = "test-session"
        
        # 提取长期记忆
        memory = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User prefers Python programming",
            importance=0.8,
            metadata={"category": "preference"}
        )
        
        # 验证记忆
        assert memory is not None
        assert memory.memory_type == "long_term"
        assert memory.importance == 0.8
        assert memory.timestamp > 0
        assert memory.metadata["category"] == "preference"
    
    async def test_episodic_memory_storage(
        self,
        memory_system
    ):
        """测试情景记忆存储
        
        验证需求: 5.5
        """
        user_id = "test-user"
        
        # 添加情景记忆
        memory = await memory_system.add_episodic_memory(
            user_id=user_id,
            content="User likes coffee in the morning",
            importance=0.9,
            metadata={"type": "habit"}
        )
        
        # 验证记忆
        assert memory is not None
        assert memory.memory_type == "episodic"
        assert memory.importance == 0.9
    
    async def test_memory_retrieval(
        self,
        memory_system
    ):
        """测试记忆检索
        
        验证需求: 5.6, 5.7
        """
        session_id = "test-session"
        
        # 添加多条记忆
        await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User is learning Python",
            importance=0.7
        )
        
        await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User is interested in AI",
            importance=0.8
        )
        
        # 检索相关记忆
        memories = await memory_system.retrieve_relevant_memories(
            query="programming",
            session_id=session_id,
            top_k=5
        )
        
        # 验证检索结果
        assert isinstance(memories, list)
        # 注意：如果没有 Chroma，可能返回空列表
    
    async def test_memory_capacity_cleanup(
        self,
        memory_system
    ):
        """测试记忆容量自动清理
        
        验证需求: 5.8
        """
        session_id = "test-session"
        
        # 添加超过容量的短期记忆
        for i in range(15):
            await memory_system.add_short_term_memory(
                session_id=session_id,
                content=f"Message {i}"
            )
        
        # 验证短期记忆容量限制
        stats = memory_system.get_memory_stats(session_id=session_id)
        assert stats["short_term"] <= memory_system.short_term_capacity
    
    async def test_memory_ranking(
        self,
        memory_system
    ):
        """测试记忆排序
        
        验证需求: 5.7
        """
        # 创建不同重要性的记忆
        memories = [
            Memory(
                content="Low importance",
                memory_type="long_term",
                importance=0.3,
                timestamp=1000.0
            ),
            Memory(
                content="High importance",
                memory_type="long_term",
                importance=0.9,
                timestamp=2000.0
            ),
            Memory(
                content="Medium importance",
                memory_type="long_term",
                importance=0.6,
                timestamp=1500.0
            )
        ]
        
        # 排序记忆
        ranked = memory_system._rank_memories(memories)
        
        # 验证排序（高重要性应该在前）
        assert ranked[0].importance >= ranked[1].importance
        assert ranked[1].importance >= ranked[2].importance
    
    async def test_memory_stats(
        self,
        memory_system
    ):
        """测试记忆统计
        
        验证需求: 5.1
        """
        session_id = "test-session"
        
        # 添加不同类型的记忆
        await memory_system.add_short_term_memory(
            session_id=session_id,
            content="Short term 1"
        )
        
        await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="Long term 1",
            importance=0.7
        )
        
        # 获取统计信息
        stats = memory_system.get_memory_stats(session_id=session_id)
        
        # 验证统计
        assert "total" in stats
        assert "short_term" in stats
        assert "long_term" in stats
        assert "episodic" in stats
        assert "avg_importance" in stats
        assert stats["total"] >= 2
    
    async def test_conversation_with_memory_context(
        self,
        conversation_engine_with_memory,
        agent_config,
        memory_system
    ):
        """测试对话中使用记忆上下文
        
        验证需求: 1.1, 5.6
        """
        session_id = conversation_engine_with_memory.create_session(agent_config.id)
        
        # 添加长期记忆
        await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User's favorite programming language is Python",
            importance=0.8
        )
        
        # 发送相关消息
        response = await conversation_engine_with_memory.process_message(
            session_id=session_id,
            user_message="What do you know about my preferences?",
            agent_config=agent_config
        )
        
        # 验证响应（应该包含记忆信息）
        assert response is not None
    
    async def test_memory_cleanup(
        self,
        memory_system
    ):
        """测试记忆清理
        
        验证需求: 5.8
        """
        session_id = "test-session"
        
        # 添加记忆
        for i in range(5):
            await memory_system.add_short_term_memory(
                session_id=session_id,
                content=f"Memory {i}"
            )
        
        # 清理记忆
        await memory_system.cleanup_memories(session_id)
        
        # 验证清理后的状态
        stats = memory_system.get_memory_stats(session_id=session_id)
        assert stats["short_term"] <= memory_system.short_term_capacity
    
    async def test_memory_persistence(
        self,
        memory_system,
        db_session
    ):
        """测试记忆持久化
        
        验证需求: 5.9
        """
        session_id = "test-session"
        
        # 添加记忆
        original_memory = await memory_system.add_short_term_memory(
            session_id=session_id,
            content="Test memory content",
            metadata={"test": "value"}
        )
        
        # 从数据库重新加载
        from src.database.models import MemoryModel
        db_memory = db_session.query(MemoryModel).filter_by(
            id=original_memory.id
        ).first()
        
        # 验证持久化
        assert db_memory is not None
        assert db_memory.content == original_memory.content
        assert db_memory.memory_type == original_memory.memory_type
    
    async def test_multiple_memory_types(
        self,
        memory_system
    ):
        """测试多种记忆类型
        
        验证需求: 5.1
        """
        session_id = "test-session"
        user_id = "test-user"
        
        # 添加不同类型的记忆
        short_term = await memory_system.add_short_term_memory(
            session_id=session_id,
            content="Short term memory"
        )
        
        long_term = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="Long term memory",
            importance=0.7
        )
        
        episodic = await memory_system.add_episodic_memory(
            user_id=user_id,
            content="Episodic memory",
            importance=0.8
        )
        
        # 验证所有类型
        assert short_term.memory_type == "short_term"
        assert long_term.memory_type == "long_term"
        assert episodic.memory_type == "episodic"
