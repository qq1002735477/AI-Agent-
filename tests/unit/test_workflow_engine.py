"""工作流引擎单元测试"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from src.workflow.workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowNode,
    WorkflowState
)
from src.conversation.conversation_engine import ConversationEngine
from src.tools.tool_manager import ToolManager
from src.agent.agent_config import AgentConfig, AgentConfigManager


@pytest.fixture
def mock_conversation_engine():
    """创建模拟的对话引擎"""
    engine = Mock(spec=ConversationEngine)
    engine.process_message = AsyncMock(return_value="Agent 响应")
    return engine


@pytest.fixture
def mock_tool_manager():
    """创建模拟的工具管理器"""
    manager = Mock(spec=ToolManager)
    manager.execute_tool = AsyncMock(return_value="工具执行结果")
    return manager


@pytest.fixture
def mock_agent_config_manager():
    """创建模拟的 Agent 配置管理器"""
    manager = Mock(spec=AgentConfigManager)
    
    # 创建模拟的 Agent 配置
    mock_config = AgentConfig(
        id="test-agent",
        name="测试 Agent",
        description="用于测试的 Agent",
        system_prompt="你是一个测试助手",
        temperature=0.7,
        max_tokens=1000
    )
    
    manager.get_agent = Mock(return_value=mock_config)
    return manager


@pytest.fixture
def workflow_engine(mock_conversation_engine, mock_tool_manager, mock_agent_config_manager):
    """创建工作流引擎实例"""
    return WorkflowEngine(
        conversation_engine=mock_conversation_engine,
        tool_manager=mock_tool_manager,
        agent_config_manager=mock_agent_config_manager
    )


class TestWorkflowNode:
    """测试 WorkflowNode 数据类"""
    
    def test_create_agent_node(self):
        """测试创建 Agent 节点"""
        node = WorkflowNode(
            id="agent_1",
            type="agent",
            config={"agent_id": "test-agent"},
            next_nodes=["node_2"]
        )
        
        assert node.id == "agent_1"
        assert node.type == "agent"
        assert node.config["agent_id"] == "test-agent"
        assert node.next_nodes == ["node_2"]
    
    def test_create_condition_node(self):
        """测试创建条件节点"""
        node = WorkflowNode(
            id="condition_1",
            type="condition",
            config={
                "condition_type": "contains",
                "condition_value": "test"
            },
            next_nodes=["node_2", "node_3"]
        )
        
        assert node.id == "condition_1"
        assert node.type == "condition"
        assert node.config["condition_type"] == "contains"
        assert len(node.next_nodes) == 2
    
    def test_create_tool_node(self):
        """测试创建工具节点"""
        node = WorkflowNode(
            id="tool_1",
            type="tool",
            config={
                "tool_name": "calculator",
                "parameters": {"expression": "1+1"}
            },
            next_nodes=[]
        )
        
        assert node.id == "tool_1"
        assert node.type == "tool"
        assert node.config["tool_name"] == "calculator"
        assert node.next_nodes == []


class TestWorkflowDefinition:
    """测试 WorkflowDefinition 数据类"""
    
    def test_create_workflow_definition(self):
        """测试创建工作流定义"""
        nodes = [
            WorkflowNode(
                id="agent_1",
                type="agent",
                config={"agent_id": "test-agent"},
                next_nodes=[]
            )
        ]
        
        workflow = WorkflowDefinition(
            name="测试工作流",
            description="这是一个测试工作流",
            nodes=nodes,
            start_node="agent_1"
        )
        
        assert workflow.name == "测试工作流"
        assert workflow.description == "这是一个测试工作流"
        assert len(workflow.nodes) == 1
        assert workflow.start_node == "agent_1"
        assert workflow.id is not None
        assert workflow.created_at > 0
    
    def test_workflow_with_multiple_nodes(self):
        """测试包含多个节点的工作流"""
        nodes = [
            WorkflowNode(
                id="agent_1",
                type="agent",
                config={"agent_id": "test-agent"},
                next_nodes=["condition_1"]
            ),
            WorkflowNode(
                id="condition_1",
                type="condition",
                config={"condition_type": "contains"},
                next_nodes=["tool_1", "agent_2"]
            ),
            WorkflowNode(
                id="tool_1",
                type="tool",
                config={"tool_name": "calculator"},
                next_nodes=[]
            ),
            WorkflowNode(
                id="agent_2",
                type="agent",
                config={"agent_id": "test-agent-2"},
                next_nodes=[]
            )
        ]
        
        workflow = WorkflowDefinition(
            name="复杂工作流",
            nodes=nodes,
            start_node="agent_1"
        )
        
        assert len(workflow.nodes) == 4
        assert workflow.start_node == "agent_1"


class TestWorkflowEngine:
    """测试 WorkflowEngine 类"""
    
    def test_workflow_engine_initialization(self, workflow_engine):
        """测试工作流引擎初始化"""
        assert workflow_engine.conversation_engine is not None
        assert workflow_engine.tool_manager is not None
        assert workflow_engine.agent_config_manager is not None
    
    @pytest.mark.asyncio
    async def test_execute_simple_agent_workflow(self, workflow_engine):
        """测试执行简单的 Agent 工作流"""
        # 创建简单工作流
        workflow = WorkflowDefinition(
            name="简单工作流",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=[]
                )
            ],
            start_node="agent_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="测试输入"
        )
        
        # 验证结果
        assert result["input"] == "测试输入"
        assert "agent_1" in result["node_outputs"]
        assert result["final_output"] == "Agent 响应"
        assert len(result["execution_log"]) > 0
        
        # 验证对话引擎被调用
        workflow_engine.conversation_engine.process_message.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_tool_workflow(self, workflow_engine):
        """测试执行工具节点工作流"""
        workflow = WorkflowDefinition(
            name="工具工作流",
            nodes=[
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={
                        "tool_name": "calculator",
                        "parameters": {"expression": "1+1"}
                    },
                    next_nodes=[]
                )
            ],
            start_node="tool_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="计算 1+1"
        )
        
        assert "tool_1" in result["node_outputs"]
        assert result["final_output"] == "工具执行结果"
        
        # 验证工具管理器被调用
        workflow_engine.tool_manager.execute_tool.assert_called_once_with(
            tool_name="calculator",
            parameters={"expression": "1+1"}
        )
    
    @pytest.mark.asyncio
    async def test_execute_sequential_workflow(self, workflow_engine):
        """测试执行顺序工作流（节点间数据传递）"""
        workflow = WorkflowDefinition(
            name="顺序工作流",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=["tool_1"]
                ),
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={
                        "tool_name": "search",
                        "input_from": "agent_1",
                        "input_param_name": "query"
                    },
                    next_nodes=[]
                )
            ],
            start_node="agent_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="搜索测试"
        )
        
        # 验证两个节点都执行了
        assert "agent_1" in result["node_outputs"]
        assert "tool_1" in result["node_outputs"]
        
        # 验证数据传递：工具节点应该使用 agent_1 的输出
        call_args = workflow_engine.tool_manager.execute_tool.call_args
        assert call_args[1]["parameters"]["query"] == "Agent 响应"
    
    @pytest.mark.asyncio
    async def test_condition_node_routing(self, workflow_engine):
        """测试条件节点路由"""
        workflow = WorkflowDefinition(
            name="条件工作流",
            nodes=[
                WorkflowNode(
                    id="condition_1",
                    type="condition",
                    config={
                        "condition_type": "contains",
                        "condition_value": "价格",
                        "input_from": "input",
                        "true_node": "tool_1",
                        "false_node": "agent_1"
                    },
                    next_nodes=["tool_1", "agent_1"]
                ),
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={"tool_name": "calculator"},
                    next_nodes=[]
                ),
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=[]
                )
            ],
            start_node="condition_1"
        )
        
        # 测试包含"价格"的输入（应该路由到 tool_1）
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="请问价格是多少？"
        )
        
        assert "tool_1" in result["node_outputs"]
        assert "agent_1" not in result["node_outputs"]
        
        # 测试不包含"价格"的输入（应该路由到 agent_1）
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="你好"
        )
        
        assert "agent_1" in result["node_outputs"]
    
    @pytest.mark.asyncio
    async def test_workflow_execution_log(self, workflow_engine):
        """测试工作流执行日志记录"""
        workflow = WorkflowDefinition(
            name="日志测试工作流",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=[]
                )
            ],
            start_node="agent_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="测试"
        )
        
        # 验证执行日志
        assert len(result["execution_log"]) > 0
        assert any("工作流开始执行" in log for log in result["execution_log"])
        assert any("执行成功" in log for log in result["execution_log"])
        assert any("工作流执行完成" in log for log in result["execution_log"])
    
    @pytest.mark.asyncio
    async def test_workflow_error_handling(self, workflow_engine):
        """测试工作流错误处理"""
        # 配置工具管理器抛出异常
        workflow_engine.tool_manager.execute_tool = AsyncMock(
            side_effect=Exception("工具执行失败")
        )
        
        workflow = WorkflowDefinition(
            name="错误处理测试",
            nodes=[
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={"tool_name": "failing_tool"},
                    next_nodes=[]
                )
            ],
            start_node="tool_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="测试"
        )
        
        # 验证错误被记录
        assert any("ERROR" in log for log in result["execution_log"])
        assert "Error:" in result["node_outputs"]["tool_1"]
    
    @pytest.mark.asyncio
    async def test_missing_agent_config(self, workflow_engine):
        """测试 Agent 配置不存在的情况"""
        # 配置 agent_config_manager 返回 None
        workflow_engine.agent_config_manager.get_agent = Mock(return_value=None)
        
        workflow = WorkflowDefinition(
            name="缺失配置测试",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "non-existent-agent"},
                    next_nodes=[]
                )
            ],
            start_node="agent_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="测试"
        )
        
        # 验证错误被记录
        assert any("不存在" in log for log in result["execution_log"])
    
    def test_create_graph(self, workflow_engine):
        """测试创建工作流图"""
        workflow = WorkflowDefinition(
            name="图创建测试",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=["agent_2"]
                ),
                WorkflowNode(
                    id="agent_2",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=[]
                )
            ],
            start_node="agent_1"
        )
        
        # 创建图
        graph = workflow_engine.create_graph(workflow)
        
        # 验证图被创建
        assert graph is not None
    
    @pytest.mark.asyncio
    async def test_condition_types(self, workflow_engine):
        """测试不同的条件类型"""
        # 测试 equals 条件
        workflow = WorkflowDefinition(
            name="条件类型测试",
            nodes=[
                WorkflowNode(
                    id="condition_1",
                    type="condition",
                    config={
                        "condition_type": "equals",
                        "condition_value": "hello",
                        "input_from": "input",
                        "true_node": "agent_1",
                        "false_node": "END"
                    },
                    next_nodes=["agent_1"]
                ),
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={"agent_id": "test-agent"},
                    next_nodes=[]
                )
            ],
            start_node="condition_1"
        )
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="hello"
        )
        
        assert "agent_1" in result["node_outputs"]
        
        # 测试 not_empty 条件
        workflow.nodes[0].config["condition_type"] = "not_empty"
        
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="任意非空内容"
        )
        
        assert "agent_1" in result["node_outputs"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
