"""集成测试：工作流执行流程

测试工作流引擎的完整执行流程
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from src.workflow.workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowNode
)
from src.conversation.conversation_engine import ConversationEngine
from src.tools.tool_manager import ToolManager, ToolDefinition
from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.llm.llm_client import LLMClient
from src.memory.memory_system import MemorySystem
from langchain_core.messages import AIMessage


def simple_tool(input_text: str) -> str:
    """简单的测试工具"""
    return f"Processed: {input_text}"


@pytest.fixture
def mock_llm_client():
    """创建模拟的 LLM 客户端"""
    client = Mock(spec=LLMClient)
    client.chat = AsyncMock(return_value=AIMessage(content="Agent response"))
    return client


@pytest.fixture
def tool_manager_with_test_tool():
    """创建包含测试工具的工具管理器"""
    manager = ToolManager()
    
    tool_def = ToolDefinition(
        name="process_text",
        description="Process text input",
        parameters={
            "type": "object",
            "properties": {
                "input_text": {"type": "string"}
            },
            "required": ["input_text"]
        },
        function=simple_tool,
        timeout=10
    )
    manager.register_tool(tool_def)
    
    return manager


@pytest.fixture
def agent_config_manager(db_session):
    """创建 Agent 配置管理器并添加测试 Agent"""
    manager = AgentConfigManager(db_session)
    
    # 创建测试 Agent
    agent = AgentConfig(
        id="test-workflow-agent",
        name="Workflow Test Agent",
        description="Agent for workflow testing",
        system_prompt="You are a helpful assistant.",
        temperature=0.7,
        max_tokens=1000,
        model_name="gpt-3.5-turbo",
        tool_ids=[],
        memory_type="buffer",
        memory_capacity=1000
    )
    
    manager.create_agent(agent)
    
    return manager


@pytest.fixture
def workflow_engine(
    mock_llm_client,
    tool_manager_with_test_tool,
    agent_config_manager,
    db_session
):
    """创建工作流引擎"""
    memory_system = MemorySystem(db_session=db_session, chroma_client=None)
    
    conversation_engine = ConversationEngine(
        llm_client=mock_llm_client,
        tool_manager=tool_manager_with_test_tool,
        db_session=db_session,
        memory_system=memory_system
    )
    
    return WorkflowEngine(
        conversation_engine=conversation_engine,
        tool_manager=tool_manager_with_test_tool,
        agent_config_manager=agent_config_manager,
        db_session=db_session
    )


@pytest.mark.asyncio
class TestWorkflowExecution:
    """测试工作流执行流程"""
    
    async def test_simple_agent_workflow(
        self,
        workflow_engine
    ):
        """测试简单的 Agent 工作流
        
        验证需求: 11.1, 11.4, 11.5
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Simple Agent Workflow",
            description="A workflow with a single agent node",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "input"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="agent_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Hello, please process this"
        )
        
        # 验证结果
        assert result is not None
        assert "node_outputs" in result
        assert "agent_1" in result["node_outputs"]
        assert "execution_log" in result
        assert len(result["execution_log"]) > 0
    
    async def test_tool_node_workflow(
        self,
        workflow_engine
    ):
        """测试工具节点工作流
        
        验证需求: 11.2, 11.7
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Tool Workflow",
            description="A workflow with a tool node",
            nodes=[
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={
                        "tool_name": "process_text",
                        "parameters": {
                            "input_text": "Test input"
                        }
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="tool_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Initial input"
        )
        
        # 验证结果
        assert result is not None
        assert "tool_1" in result["node_outputs"]
        assert "Processed: Test input" in result["node_outputs"]["tool_1"]
    
    async def test_condition_node_workflow(
        self,
        workflow_engine
    ):
        """测试条件节点工作流
        
        验证需求: 11.2, 11.6
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Condition Workflow",
            description="A workflow with a condition node",
            nodes=[
                WorkflowNode(
                    id="condition_1",
                    type="condition",
                    config={
                        "condition_type": "contains",
                        "condition_value": "hello",
                        "input_from": "input",
                        "true_node": "agent_1",
                        "false_node": "END"
                    },
                    next_nodes=["agent_1", "END"]
                ),
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "input"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="condition_1"
        )
        
        # 执行工作流（条件为真）
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="hello world"
        )
        
        # 验证条件为真时执行了 agent_1
        assert "agent_1" in result["node_outputs"]
        
        # 执行工作流（条件为假）
        result2 = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="goodbye world"
        )
        
        # 验证条件为假时没有执行 agent_1
        assert "agent_1" not in result2["node_outputs"]
    
    async def test_sequential_workflow(
        self,
        workflow_engine
    ):
        """测试顺序执行工作流
        
        验证需求: 11.3, 11.4, 11.7
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Sequential Workflow",
            description="A workflow with sequential nodes",
            nodes=[
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={
                        "tool_name": "process_text",
                        "parameters": {
                            "input_text": "Step 1"
                        }
                    },
                    next_nodes=["agent_1"]
                ),
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "tool_1"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="tool_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Initial input"
        )
        
        # 验证两个节点都执行了
        assert "tool_1" in result["node_outputs"]
        assert "agent_1" in result["node_outputs"]
        
        # 验证执行顺序
        log = result["execution_log"]
        tool_log_idx = next(i for i, l in enumerate(log) if "tool_1" in l)
        agent_log_idx = next(i for i, l in enumerate(log) if "agent_1" in l)
        assert tool_log_idx < agent_log_idx
    
    async def test_workflow_execution_log(
        self,
        workflow_engine
    ):
        """测试工作流执行日志
        
        验证需求: 11.8
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Logging Workflow",
            description="Test execution logging",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "input"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="agent_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Test input"
        )
        
        # 验证执行日志
        assert "execution_log" in result
        log = result["execution_log"]
        assert len(log) > 0
        assert any("开始执行" in entry for entry in log)
        assert any("agent_1" in entry for entry in log)
        assert any("完成" in entry for entry in log)
    
    async def test_workflow_error_handling(
        self,
        workflow_engine
    ):
        """测试工作流错误处理
        
        验证需求: 11.4
        """
        # 定义包含不存在 Agent 的工作流
        workflow = WorkflowDefinition(
            name="Error Workflow",
            description="Test error handling",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "nonexistent-agent",
                        "input_from": "input"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="agent_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Test input"
        )
        
        # 验证错误被记录
        assert "execution_log" in result
        assert any("ERROR" in entry or "不存在" in entry for entry in result["execution_log"])
    
    async def test_workflow_save_and_load(
        self,
        workflow_engine
    ):
        """测试工作流保存和加载
        
        验证需求: 11.1
        """
        # 定义工作流
        workflow = WorkflowDefinition(
            name="Persistent Workflow",
            description="Test workflow persistence",
            nodes=[
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "input"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="agent_1"
        )
        
        # 保存工作流
        saved_workflow = await workflow_engine.save_workflow(workflow)
        assert saved_workflow.id == workflow.id
        
        # 加载工作流
        loaded_workflow = await workflow_engine.get_workflow(workflow.id)
        assert loaded_workflow is not None
        assert loaded_workflow.name == workflow.name
        assert len(loaded_workflow.nodes) == len(workflow.nodes)
    
    async def test_workflow_list(
        self,
        workflow_engine
    ):
        """测试列出所有工作流
        
        验证需求: 11.1
        """
        # 创建多个工作流
        for i in range(3):
            workflow = WorkflowDefinition(
                name=f"Workflow {i}",
                description=f"Test workflow {i}",
                nodes=[
                    WorkflowNode(
                        id="agent_1",
                        type="agent",
                        config={"agent_id": "test-workflow-agent"},
                        next_nodes=["END"]
                    )
                ],
                start_node="agent_1"
            )
            await workflow_engine.save_workflow(workflow)
        
        # 列出所有工作流
        workflows = await workflow_engine.list_workflows()
        assert len(workflows) >= 3
    
    async def test_complex_workflow(
        self,
        workflow_engine
    ):
        """测试复杂工作流（多节点、多类型）
        
        验证需求: 11.1, 11.2, 11.3, 11.4
        """
        # 定义复杂工作流
        workflow = WorkflowDefinition(
            name="Complex Workflow",
            description="A complex workflow with multiple node types",
            nodes=[
                WorkflowNode(
                    id="tool_1",
                    type="tool",
                    config={
                        "tool_name": "process_text",
                        "parameters": {"input_text": "Initial"}
                    },
                    next_nodes=["condition_1"]
                ),
                WorkflowNode(
                    id="condition_1",
                    type="condition",
                    config={
                        "condition_type": "not_empty",
                        "input_from": "tool_1",
                        "true_node": "agent_1",
                        "false_node": "END"
                    },
                    next_nodes=["agent_1", "END"]
                ),
                WorkflowNode(
                    id="agent_1",
                    type="agent",
                    config={
                        "agent_id": "test-workflow-agent",
                        "input_from": "tool_1"
                    },
                    next_nodes=["END"]
                )
            ],
            start_node="tool_1"
        )
        
        # 执行工作流
        result = await workflow_engine.execute_workflow(
            workflow_def=workflow,
            input_data="Complex input"
        )
        
        # 验证所有节点都执行了
        assert "tool_1" in result["node_outputs"]
        assert "agent_1" in result["node_outputs"]
        
        # 验证最终输出
        assert result["final_output"] is not None
