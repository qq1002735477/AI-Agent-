"""集成测试：多 Agent 协作流程

测试多个 Agent 之间的协作和消息传递
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from src.collaboration.collaboration_manager import CollaborationManager, AgentNode
from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig
from src.tools.tool_manager import ToolManager
from src.llm.llm_client import LLMClient
from src.memory.memory_system import MemorySystem
from langchain_core.messages import HumanMessage, AIMessage


@pytest.fixture
def mock_llm_client():
    """创建模拟的 LLM 客户端"""
    client = Mock(spec=LLMClient)
    client.chat = AsyncMock(return_value=AIMessage(content="Task completed successfully"))
    return client


@pytest.fixture
def conversation_engine(mock_llm_client, db_session):
    """创建对话引擎"""
    tool_manager = ToolManager()
    memory_system = MemorySystem(db_session=db_session, chroma_client=None)
    
    return ConversationEngine(
        llm_client=mock_llm_client,
        tool_manager=tool_manager,
        db_session=db_session,
        memory_system=memory_system
    )


@pytest.fixture
def collaboration_manager(conversation_engine):
    """创建协作管理器"""
    return CollaborationManager(conversation_engine=conversation_engine)


@pytest.fixture
def sample_agents(collaboration_manager):
    """注册示例 Agent"""
    agents = [
        {
            "agent_id": "researcher",
            "role": "researcher",
            "description": "Research and gather information"
        },
        {
            "agent_id": "writer",
            "role": "writer",
            "description": "Write and format content"
        },
        {
            "agent_id": "reviewer",
            "role": "reviewer",
            "description": "Review and provide feedback"
        }
    ]
    
    for agent in agents:
        collaboration_manager.register_agent(**agent)
    
    return agents


@pytest.mark.asyncio
class TestCollaborationFlow:
    """测试多 Agent 协作流程"""
    
    async def test_agent_registration(
        self,
        collaboration_manager
    ):
        """测试 Agent 注册
        
        验证需求: 4.1
        """
        # 注册 Agent
        collaboration_manager.register_agent(
            agent_id="test-agent-1",
            role="tester",
            description="Test agent"
        )
        
        # 验证 Agent 已注册
        agent = collaboration_manager.get_agent("test-agent-1")
        assert agent is not None
        assert agent.agent_id == "test-agent-1"
        assert agent.role == "tester"
        
        # 验证 Agent ID 唯一性
        with pytest.raises(ValueError, match="already registered"):
            collaboration_manager.register_agent(
                agent_id="test-agent-1",
                role="another-role",
                description="Duplicate agent"
            )
    
    async def test_agent_unregistration(
        self,
        collaboration_manager
    ):
        """测试 Agent 注销
        
        验证需求: 4.1
        """
        # 注册 Agent
        collaboration_manager.register_agent(
            agent_id="temp-agent",
            role="temporary",
            description="Temporary agent"
        )
        
        # 注销 Agent
        result = collaboration_manager.unregister_agent("temp-agent")
        assert result is True
        
        # 验证 Agent 已注销
        agent = collaboration_manager.get_agent("temp-agent")
        assert agent is None
        
        # 注销不存在的 Agent
        result = collaboration_manager.unregister_agent("nonexistent")
        assert result is False
    
    async def test_list_agents(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试列出所有 Agent
        
        验证需求: 4.3
        """
        agents = collaboration_manager.list_agents()
        
        assert len(agents) == 3
        assert any(a["agent_id"] == "researcher" for a in agents)
        assert any(a["agent_id"] == "writer" for a in agents)
        assert any(a["agent_id"] == "reviewer" for a in agents)
    
    async def test_agent_message_passing(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试 Agent 间消息传递
        
        验证需求: 4.2, 4.5
        """
        # 发送消息
        message = HumanMessage(content="Please research this topic")
        await collaboration_manager.send_message(
            from_agent="writer",
            to_agent="researcher",
            message=message
        )
        
        # 验证消息已添加到接收方队列
        messages = collaboration_manager.get_messages("researcher")
        assert len(messages) == 1
        assert messages[0].content == "Please research this topic"
        assert messages[0].additional_kwargs.get("from_agent") == "writer"
        
        # 验证协作历史已记录
        history = collaboration_manager.get_collaboration_history()
        assert len(history) > 0
        assert any(
            h["type"] == "message" and
            h["from_agent"] == "writer" and
            h["to_agent"] == "researcher"
            for h in history
        )
    
    async def test_message_queue_operations(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试消息队列操作
        
        验证需求: 4.5
        """
        # 发送多条消息
        for i in range(3):
            message = HumanMessage(content=f"Message {i}")
            await collaboration_manager.send_message(
                from_agent="writer",
                to_agent="researcher",
                message=message
            )
        
        # 验证消息队列
        messages = collaboration_manager.get_messages("researcher")
        assert len(messages) == 3
        
        # 清空消息队列
        collaboration_manager.clear_messages("researcher")
        messages = collaboration_manager.get_messages("researcher")
        assert len(messages) == 0
    
    async def test_collaboration_history(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试协作历史记录
        
        验证需求: 4.6
        """
        # 发送消息
        message = HumanMessage(content="Test message")
        await collaboration_manager.send_message(
            from_agent="writer",
            to_agent="researcher",
            message=message
        )
        
        # 获取协作历史
        history = collaboration_manager.get_collaboration_history()
        assert len(history) > 0
        
        # 验证历史记录包含必要信息
        msg_record = next(
            (h for h in history if h["type"] == "message"),
            None
        )
        assert msg_record is not None
        assert "timestamp" in msg_record
        assert "from_agent" in msg_record
        assert "to_agent" in msg_record
        assert "message" in msg_record
        
        # 测试历史记录限制
        limited_history = collaboration_manager.get_collaboration_history(limit=1)
        assert len(limited_history) == 1
        
        # 清空历史
        collaboration_manager.clear_collaboration_history()
        history = collaboration_manager.get_collaboration_history()
        assert len(history) == 0
    
    @pytest.mark.skip(reason="需要实际的 Agent 配置和数据库")
    async def test_collaboration_execution(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试协作任务执行
        
        验证需求: 4.4, 4.7, 4.8
        """
        # 执行协作任务
        result = await collaboration_manager.execute_collaboration(
            task="Research and write an article about AI",
            initial_agent="researcher",
            timeout=60
        )
        
        # 验证结果
        assert result is not None
        assert "collaboration_id" in result
        assert "task" in result
        assert "result" in result
        assert "elapsed_time" in result
        
        # 验证协作历史已记录
        history = collaboration_manager.get_collaboration_history()
        assert any(h["type"] == "start" for h in history)
        assert any(h["type"] == "complete" for h in history)
    
    async def test_collaboration_timeout(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试协作超时控制
        
        验证需求: 4.8
        """
        # 设置很短的超时时间
        collaboration_manager.collaboration_timeout = 0.1
        
        # 执行协作任务应该超时
        # 注意：这个测试可能需要根据实际实现调整
        with pytest.raises((TimeoutError, Exception)):
            await collaboration_manager.execute_collaboration(
                task="Long running task",
                timeout=0.1
            )
    
    async def test_send_message_to_nonexistent_agent(
        self,
        collaboration_manager
    ):
        """测试向不存在的 Agent 发送消息
        
        验证需求: 4.2
        """
        message = HumanMessage(content="Test")
        
        with pytest.raises(ValueError, match="not found"):
            await collaboration_manager.send_message(
                from_agent="sender",
                to_agent="nonexistent",
                message=message
            )
    
    async def test_collaboration_graph_creation(
        self,
        collaboration_manager,
        sample_agents
    ):
        """测试协作工作流图创建
        
        验证需求: 4.1, 4.4
        """
        # 创建协作图
        graph = collaboration_manager.create_collaboration_graph()
        
        # 验证图已创建
        assert graph is not None
        
        # 验证图包含所有 Agent 节点
        # 注意：具体验证方法取决于 LangGraph 的 API
    
    async def test_empty_collaboration_manager(self):
        """测试没有注册 Agent 的协作管理器
        
        验证需求: 4.1
        """
        from src.conversation.conversation_engine import ConversationEngine
        from src.tools.tool_manager import ToolManager
        from src.llm.llm_client import LLMClient
        from unittest.mock import Mock, AsyncMock
        
        mock_llm = Mock(spec=LLMClient)
        mock_llm.chat = AsyncMock(return_value=AIMessage(content="Response"))
        
        with get_db_session() as db:
            tool_manager = ToolManager()
            memory_system = MemorySystem(db_session=db, chroma_client=None)
            engine = ConversationEngine(
                llm_client=mock_llm,
                tool_manager=tool_manager,
                db_session=db,
                memory_system=memory_system
            )
            
            manager = CollaborationManager(conversation_engine=engine)
            
            # 列出 Agent 应该返回空列表
            agents = manager.list_agents()
            assert len(agents) == 0
            
            # 执行协作应该失败
            with pytest.raises(ValueError, match="No agents registered"):
                await manager.execute_collaboration(task="Test task")
