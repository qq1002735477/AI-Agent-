"""工作流引擎使用示例

演示如何使用 WorkflowEngine 创建和执行工作流。
"""

import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.workflow.workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowNode
)
from src.conversation.conversation_engine import ConversationEngine
from src.tools.tool_manager import ToolManager
from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.llm.llm_client import LLMClient, LLMConfig
from src.database.models import Base


async def main():
    """主函数"""
    
    # 1. 设置数据库
    engine = create_engine("sqlite:///./test_workflow.db")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db_session = SessionLocal()
    
    # 2. 初始化组件
    llm_config = LLMConfig(
        api_base="https://api.openai.com/v1",
        api_key="your-api-key-here",
        model_name="gpt-3.5-turbo"
    )
    llm_client = LLMClient(llm_config)
    
    tool_manager = ToolManager()
    
    # 注册示例工具
    from src.tools.built_in_tools import register_built_in_tools
    register_built_in_tools(tool_manager)
    
    agent_config_manager = AgentConfigManager(db_session)
    
    # 创建示例 Agent
    agent_config = AgentConfig(
        name="客服助手",
        description="处理客户咨询的 AI 助手",
        system_prompt="你是一个专业的客服助手，负责回答客户问题。",
        temperature=0.7,
        max_tokens=1000
    )
    agent_config_manager.create_agent(agent_config)
    
    conversation_engine = ConversationEngine(
        llm_client=llm_client,
        tool_manager=tool_manager,
        db_session=db_session
    )
    
    workflow_engine = WorkflowEngine(
        conversation_engine=conversation_engine,
        tool_manager=tool_manager,
        agent_config_manager=agent_config_manager
    )
    
    # 3. 定义工作流
    
    # 示例 1: 简单的单 Agent 工作流
    simple_workflow = WorkflowDefinition(
        name="简单客服工作流",
        description="使用单个 Agent 处理客户请求",
        nodes=[
            WorkflowNode(
                id="agent_1",
                type="agent",
                config={
                    "agent_id": agent_config.id,
                    "input_from": "input"
                },
                next_nodes=["END"]
            )
        ],
        start_node="agent_1"
    )
    
    print("=" * 60)
    print("示例 1: 简单的单 Agent 工作流")
    print("=" * 60)
    
    result = await workflow_engine.execute_workflow(
        workflow_def=simple_workflow,
        input_data="你好，我想了解你们的产品信息。"
    )
    
    print(f"\n输入: {result['input']}")
    print(f"\n最终输出: {result['final_output']}")
    print(f"\n执行日志:")
    for log in result['execution_log']:
        print(f"  - {log}")
    
    # 示例 2: 带条件判断的工作流
    conditional_workflow = WorkflowDefinition(
        name="条件判断工作流",
        description="根据输入内容路由到不同的处理节点",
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
                config={
                    "tool_name": "calculator",
                    "parameters": {
                        "expression": "100 * 0.8"
                    }
                },
                next_nodes=["END"]
            ),
            WorkflowNode(
                id="agent_1",
                type="agent",
                config={
                    "agent_id": agent_config.id,
                    "input_from": "input"
                },
                next_nodes=["END"]
            )
        ],
        start_node="condition_1"
    )
    
    print("\n" + "=" * 60)
    print("示例 2: 带条件判断的工作流")
    print("=" * 60)
    
    # 测试包含"价格"的输入
    result = await workflow_engine.execute_workflow(
        workflow_def=conditional_workflow,
        input_data="请问你们产品的价格是多少？"
    )
    
    print(f"\n输入: {result['input']}")
    print(f"\n最终输出: {result['final_output']}")
    print(f"\n执行日志:")
    for log in result['execution_log']:
        print(f"  - {log}")
    
    # 测试不包含"价格"的输入
    result = await workflow_engine.execute_workflow(
        workflow_def=conditional_workflow,
        input_data="你们的产品有哪些功能？"
    )
    
    print(f"\n输入: {result['input']}")
    print(f"\n最终输出: {result['final_output']}")
    print(f"\n执行日志:")
    for log in result['execution_log']:
        print(f"  - {log}")
    
    # 示例 3: 多节点串联工作流
    sequential_workflow = WorkflowDefinition(
        name="多节点串联工作流",
        description="多个节点按顺序执行，数据在节点间传递",
        nodes=[
            WorkflowNode(
                id="agent_1",
                type="agent",
                config={
                    "agent_id": agent_config.id,
                    "input_from": "input"
                },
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
                next_nodes=["agent_2"]
            ),
            WorkflowNode(
                id="agent_2",
                type="agent",
                config={
                    "agent_id": agent_config.id,
                    "input_from": "tool_1"
                },
                next_nodes=["END"]
            )
        ],
        start_node="agent_1"
    )
    
    print("\n" + "=" * 60)
    print("示例 3: 多节点串联工作流")
    print("=" * 60)
    
    result = await workflow_engine.execute_workflow(
        workflow_def=sequential_workflow,
        input_data="帮我搜索最新的 AI 技术趋势"
    )
    
    print(f"\n输入: {result['input']}")
    print(f"\n节点输出:")
    for node_id, output in result['node_outputs'].items():
        print(f"  {node_id}: {str(output)[:100]}...")
    print(f"\n最终输出: {result['final_output'][:200]}...")
    print(f"\n执行日志:")
    for log in result['execution_log']:
        print(f"  - {log}")
    
    # 清理
    db_session.close()
    print("\n" + "=" * 60)
    print("示例执行完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
