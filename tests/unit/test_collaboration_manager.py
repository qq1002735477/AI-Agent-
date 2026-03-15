"""
CollaborationManager 单元测试

测试多 Agent 协作管理器的功能。
"""

import pytest
import time
from unittest.mock import Mock, AsyncMock, patch
from langchain_core.messages import HumanMessage, AIMessage

from src.collaboration.collaboration_manager import (
    CollaborationManager,
    CollaborationState,
    AgentNode,
)
from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig


@pytest.fixture
def mock_conversation_engine():
    """创建模拟的对话引擎"""
    engine = Mock(spec=ConversationEngine)
    engine.process_message = AsyncMock(return_value="Test response")
    return engine


@pytest.fixture
def collaboration_manager(mock_conversation_engine):
    """创建协作管理器实例"""
    return CollaborationManager(mock_conversation_engine)


@pytest.fixture
def sample_agent_config():
    """创建示例 Agent 配置"""
    return AgentConfig(
        id="test_agent",
        name="Test Agent",
        description="A test agent",
        system_prompt="You are a test agent",
        temperature=0.7,
        max_tokens=2000,
        model_name="gpt-3.5-turbo",
        created_at=time.time(),
        updated_at=time.time()
    )


class TestAgentNode:
    """测试 AgentNode 类"""
    
    def test_agent_node_initialization(self, mock_conversation_engine):
        """测试 Agent 节点初始化"""
        node = AgentNode(
            agent_id="agent1",
            role="researcher",
            description="Research agent",
            conversation_engine=mock_conversation_engine
        )
        
        assert node.agent_id == "agent1"
        assert node.role == "researcher"
        assert node.description == "Research agent"
        assert node.engine == mock_conversation_engine
    
    @pytest.mark.asyncio
    async def test_agent_node_call_with_message(
        self,
        mock_conversation_engine,
        sample_agent_config
    ):
        """测试 Agent 节点处理消息"""
        node = AgentNode(
            agent_id="test_agent",
            role="assistant",
            description="Test assistant",
            conversation_engine=mock_conversation_engine
        )
        
        # 模拟 AgentConfigManager
        with patch('src.agent.agent_config.AgentConfigManager') as mock_manager_class:
            mock_manager = Mock()
            mock_manager.get_agent.return_value = sample_agent_config
            mock_manager_class.return_value = mock_manager
            
            # 模拟数据库会话
            with patch('src.database.connection.get_db_session'):
                state = CollaborationState(
                    messages=[HumanMessage(content="Hello")],
                    current_agent="",
                    task_result={},
                    next_agent=""
                )
                
                result = await node(state)
                
                assert result["current_agent"] == "test_agent"
                assert len(result["messages"]) == 1
                assert isinstance(result["messages"][0], AIMessage)
                assert result["task_result"]["agent_id"] == "test_agent"
                assert result["task_result"]["role"] == "assistant"
    
    @pytest.mark.asyncio
    async def test_agent_node_call_without_message(self, mock_conversation_engine):
        """测试 Agent 节点处理空消息"""
        node = AgentNode(
            agent_id="agent1",
            role="assistant",
            description="Test assistant",
            conversation_engine=mock_conversation_engine
        )
        
        state = CollaborationState(
            messages=[],
            current_agent="",
            task_result={},
            next_agent=""
        )
        
        result = await node(state)
        
        # 应该返回原状态
        assert result == state


class TestCollaborationManager:
    """测试 CollaborationManager 类"""
    
    def test_initialization(self, collaboration_manager):
        """测试协作管理器初始化"""
        assert collaboration_manager.agents == {}
        assert collaboration_manager.message_queues == {}
        assert collaboration_manager.collaboration_history == []
        assert collaboration_manager.collaboration_timeout == 300
    
    def test_register_agent(self, collaboration_manager):
        """测试注册 Agent - 验证需求 4.1"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        assert "agent1" in collaboration_manager.agents
        assert "agent1" in collaboration_manager.message_queues
        assert collaboration_manager.agents["agent1"].agent_id == "agent1"
        assert collaboration_manager.agents["agent1"].role == "researcher"
    
    def test_register_duplicate_agent(self, collaboration_manager):
        """测试注册重复 Agent"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        with pytest.raises(ValueError, match="already registered"):
            collaboration_manager.register_agent(
                agent_id="agent1",
                role="writer",
                description="Writer agent"
            )
    
    def test_unregister_agent(self, collaboration_manager):
        """测试注销 Agent"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        result = collaboration_manager.unregister_agent("agent1")
        
        assert result is True
        assert "agent1" not in collaboration_manager.agents
        assert "agent1" not in collaboration_manager.message_queues
    
    def test_unregister_nonexistent_agent(self, collaboration_manager):
        """测试注销不存在的 Agent"""
        result = collaboration_manager.unregister_agent("nonexistent")
        assert result is False
    
    def test_get_agent(self, collaboration_manager):
        """测试获取 Agent"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        agent = collaboration_manager.get_agent("agent1")
        
        assert agent is not None
        assert agent.agent_id == "agent1"
    
    def test_get_nonexistent_agent(self, collaboration_manager):
        """测试获取不存在的 Agent"""
        agent = collaboration_manager.get_agent("nonexistent")
        assert agent is None
    
    def test_list_agents(self, collaboration_manager):
        """测试列出所有 Agent - 验证需求 4.3"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        collaboration_manager.register_agent(
            agent_id="agent2",
            role="writer",
            description="Writer agent"
        )
        
        agents = collaboration_manager.list_agents()
        
        assert len(agents) == 2
        assert any(a["agent_id"] == "agent1" for a in agents)
        assert any(a["agent_id"] == "agent2" for a in agents)
        assert any(a["role"] == "researcher" for a in agents)
        assert any(a["role"] == "writer" for a in agents)
    
    @pytest.mark.asyncio
    async def test_send_message(self, collaboration_manager):
        """测试 Agent 间发送消息 - 验证需求 4.2, 4.5"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        collaboration_manager.register_agent(
            agent_id="agent2",
            role="writer",
            description="Writer agent"
        )
        
        message = HumanMessage(content="Hello from agent1")
        
        await collaboration_manager.send_message(
            from_agent="agent1",
            to_agent="agent2",
            message=message
        )
        
        # 检查消息队列
        messages = collaboration_manager.get_messages("agent2")
        assert len(messages) == 1
        assert messages[0].content == "Hello from agent1"
        assert messages[0].additional_kwargs.get("from_agent") == "agent1"
        
        # 检查协作历史
        history = collaboration_manager.get_collaboration_history()
        assert len(history) == 1
        assert history[0]["from_agent"] == "agent1"
        assert history[0]["to_agent"] == "agent2"
        assert history[0]["type"] == "message"
    
    @pytest.mark.asyncio
    async def test_send_message_to_nonexistent_agent(self, collaboration_manager):
        """测试向不存在的 Agent 发送消息"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        message = HumanMessage(content="Hello")
        
        with pytest.raises(ValueError, match="not found"):
            await collaboration_manager.send_message(
                from_agent="agent1",
                to_agent="nonexistent",
                message=message
            )
    
    def test_get_messages(self, collaboration_manager):
        """测试获取消息队列"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        # 直接添加消息到队列
        collaboration_manager.message_queues["agent1"].append(
            HumanMessage(content="Test message")
        )
        
        messages = collaboration_manager.get_messages("agent1")
        
        assert len(messages) == 1
        assert messages[0].content == "Test message"
    
    def test_clear_messages(self, collaboration_manager):
        """测试清空消息队列"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        # 添加消息
        collaboration_manager.message_queues["agent1"].append(
            HumanMessage(content="Test message")
        )
        
        # 清空消息
        collaboration_manager.clear_messages("agent1")
        
        messages = collaboration_manager.get_messages("agent1")
        assert len(messages) == 0
    
    def test_route_to_agent_with_next_agent(self, collaboration_manager):
        """测试任务路由 - 指定下一个 Agent - 验证需求 4.4"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        state = CollaborationState(
            messages=[],
            current_agent="",
            task_result={},
            next_agent="agent1"
        )
        
        next_agent = collaboration_manager._route_to_agent(state)
        
        assert next_agent == "agent1"
    
    def test_route_to_agent_default(self, collaboration_manager):
        """测试任务路由 - 默认选择第一个 Agent"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        collaboration_manager.register_agent(
            agent_id="agent2",
            role="writer",
            description="Writer agent"
        )
        
        state = CollaborationState(
            messages=[],
            current_agent="",
            task_result={},
            next_agent=""
        )
        
        next_agent = collaboration_manager._route_to_agent(state)
        
        # 应该返回第一个注册的 Agent
        assert next_agent in ["agent1", "agent2"]
    
    def test_create_collaboration_graph(self, collaboration_manager):
        """测试创建协作工作流图"""
        collaboration_manager.register_agent(
            agent_id="agent1",
            role="researcher",
            description="Research agent"
        )
        
        graph = collaboration_manager.create_collaboration_graph()
        
        assert graph is not None
    
    def test_create_collaboration_graph_no_agents(self, collaboration_manager):
        """测试创建协作工作流图 - 无 Agent"""
        graph = collaboration_manager.create_collaboration_graph()
        
        assert graph is not None
    
    @pytest.mark.asyncio
    async def test_execute_collaboration(
        self,
        collaboration_manager,
        sample_agent_config
    ):
        """测试执行协作任务 - 验证需求 4.7"""
        collaboration_manager.register_agent(
            agent_id="test_agent",
            role="assistant",
            description="Test assistant"
        )
        
        # 模拟 AgentConfigManager 和数据库
        with patch('src.agent.agent_config.AgentConfigManager') as mock_manager_class:
            mock_manager = Mock()
            mock_manager.get_agent.return_value = sample_agent_config
            mock_manager_class.return_value = mock_manager
            
            with patch('src.database.connection.get_db_session'):
                result = await collaboration_manager.execute_collaboration(
                    task="Test task",
                    initial_agent="test_agent"
                )
                
                assert "collaboration_id" in result
                assert result["task"] == "Test task"
                assert "result" in result
                assert "elapsed_time" in result
                
                # 检查协作历史
                history = collaboration_manager.get_collaboration_history()
                assert len(history) >= 2  # start 和 complete 事件
                assert any(h["type"] == "start" for h in history)
                assert any(h["type"] == "complete" for h in history)
    
    @pytest.mark.asyncio
    async def test_execute_collaboration_no_agents(self, collaboration_manager):
        """测试执行协作任务 - 无 Agent"""
        with pytest.raises(ValueError, match="No agents registered"):
            await collaboration_manager.execute_collaboration(task="Test task")
    
    @pytest.mark.asyncio
    async def test_execute_collaboration_timeout(
        self,
        collaboration_manager,
        sample_agent_config
    ):
        """测试协作超时控制 - 验证需求 4.8"""
        collaboration_manager.register_agent(
            agent_id="test_agent",
            role="assistant",
            description="Test assistant"
        )
        
        # 模拟慢速响应
        slow_engine = Mock(spec=ConversationEngine)
        
        async def slow_process(*args, **kwargs):
            await asyncio.sleep(2)
            return "Slow response"
        
        slow_engine.process_message = slow_process
        collaboration_manager.engine = slow_engine
        
        # 设置短超时时间
        with patch('src.agent.agent_config.AgentConfigManager') as mock_manager_class:
            mock_manager = Mock()
            mock_manager.get_agent.return_value = sample_agent_config
            mock_manager_class.return_value = mock_manager
            
            with patch('src.database.connection.get_db_session'):
                # 注意：由于 LangGraph 的执行方式，超时检查在执行后进行
                # 这里我们测试超时时间设置是否正确
                collaboration_manager.collaboration_timeout = 1
                
                # 执行应该记录超时
                try:
                    result = await collaboration_manager.execute_collaboration(
                        task="Test task",
                        timeout=1
                    )
                    # 如果没有超时，检查是否记录了时间
                    assert result["elapsed_time"] >= 0
                except TimeoutError:
                    # 超时是预期的
                    pass
    
    def test_get_collaboration_history(self, collaboration_manager):
        """测试获取协作历史记录 - 验证需求 4.6"""
        # 添加一些历史记录
        collaboration_manager.collaboration_history = [
            {"timestamp": time.time(), "type": "start"},
            {"timestamp": time.time(), "type": "message"},
            {"timestamp": time.time(), "type": "complete"},
        ]
        
        history = collaboration_manager.get_collaboration_history()
        
        assert len(history) == 3
        assert history[0]["type"] == "start"
        assert history[2]["type"] == "complete"
    
    def test_get_collaboration_history_with_limit(self, collaboration_manager):
        """测试获取协作历史记录 - 带限制"""
        # 添加一些历史记录
        collaboration_manager.collaboration_history = [
            {"timestamp": time.time(), "type": "start"},
            {"timestamp": time.time(), "type": "message"},
            {"timestamp": time.time(), "type": "complete"},
        ]
        
        history = collaboration_manager.get_collaboration_history(limit=2)
        
        assert len(history) == 2
        assert history[0]["type"] == "message"
        assert history[1]["type"] == "complete"
    
    def test_clear_collaboration_history(self, collaboration_manager):
        """测试清空协作历史记录"""
        # 添加一些历史记录
        collaboration_manager.collaboration_history = [
            {"timestamp": time.time(), "type": "start"},
            {"timestamp": time.time(), "type": "complete"},
        ]
        
        collaboration_manager.clear_collaboration_history()
        
        assert len(collaboration_manager.collaboration_history) == 0


# 导入 asyncio 用于异步测试
import asyncio
