"""工作流引擎实现

使用 LangGraph StateGraph 实现工作流编排，支持 Agent 节点、条件节点和工具节点。
"""

import uuid
import time
from datetime import datetime
from typing import Dict, Any, List, Literal, Callable, Optional, TypedDict, Annotated
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
import operator

from src.conversation.conversation_engine import ConversationEngine
from src.tools.tool_manager import ToolManager
from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WorkflowState(TypedDict):
    """工作流状态
    
    使用 TypedDict 定义工作流执行过程中的状态。
    """
    input: str
    current_node: str
    node_outputs: Dict[str, Any]
    final_output: str
    execution_log: List[str]


class WorkflowNode(BaseModel):
    """工作流节点定义
    
    定义工作流中的单个节点，包括节点类型、配置和连接关系。
    """
    id: str = Field(..., description="节点唯一标识符")
    type: Literal["agent", "condition", "tool"] = Field(..., description="节点类型")
    config: Dict[str, Any] = Field(default_factory=dict, description="节点配置")
    next_nodes: List[str] = Field(default_factory=list, description="下一个节点ID列表")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "agent_1",
                "type": "agent",
                "config": {
                    "agent_id": "customer-support-agent",
                    "input_from": "input"
                },
                "next_nodes": ["condition_1"]
            }
        }


class WorkflowDefinition(BaseModel):
    """工作流定义
    
    定义完整的工作流，包括所有节点和起始节点。
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="工作流ID")
    name: str = Field(..., description="工作流名称")
    description: str = Field(default="", description="工作流描述")
    nodes: List[WorkflowNode] = Field(..., description="工作流节点列表")
    start_node: str = Field(..., description="起始节点ID")
    created_at: float = Field(default_factory=time.time, description="创建时间戳")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Customer Support Workflow",
                "description": "处理客户支持请求的工作流",
                "nodes": [
                    {
                        "id": "agent_1",
                        "type": "agent",
                        "config": {"agent_id": "support-agent"},
                        "next_nodes": ["end"]
                    }
                ],
                "start_node": "agent_1"
            }
        }


class WorkflowEngine:
    """工作流引擎
    
    使用 LangGraph StateGraph 构建和执行工作流。
    支持 Agent 节点、条件判断节点和工具调用节点。
    """
    
    def __init__(
        self,
        conversation_engine: ConversationEngine,
        tool_manager: ToolManager,
        agent_config_manager: AgentConfigManager = None,
        db_session: Session = None
    ):
        """
        初始化工作流引擎
        
        Args:
            conversation_engine: 对话引擎实例
            tool_manager: 工具管理器实例
            agent_config_manager: Agent 配置管理器实例
            db_session: 数据库会话
        """
        self.conversation_engine = conversation_engine
        self.tool_manager = tool_manager
        self.agent_config_manager = agent_config_manager
        self.db = db_session
        
        logger.info("工作流引擎初始化完成")
    
    def create_graph(self, workflow_def: WorkflowDefinition) -> StateGraph:
        """
        创建工作流图
        
        根据工作流定义构建 LangGraph StateGraph。
        
        Args:
            workflow_def: 工作流定义
            
        Returns:
            编译后的 StateGraph
        """
        logger.info(
            "创建工作流图",
            extra={
                "workflow_id": workflow_def.id,
                "workflow_name": workflow_def.name,
                "num_nodes": len(workflow_def.nodes)
            }
        )
        
        # 创建状态图
        graph = StateGraph(WorkflowState)
        
        # 创建节点ID到节点对象的映射
        node_map = {node.id: node for node in workflow_def.nodes}
        
        # 添加节点
        for node in workflow_def.nodes:
            if node.type == "agent":
                graph.add_node(node.id, self._create_agent_node(node))
            elif node.type == "condition":
                graph.add_node(node.id, self._create_condition_node(node))
            elif node.type == "tool":
                graph.add_node(node.id, self._create_tool_node(node))
            else:
                logger.warning(
                    f"未知节点类型: {node.type}",
                    extra={"node_id": node.id}
                )
        
        # 添加边和条件边
        for node in workflow_def.nodes:
            if node.type == "condition":
                # 条件节点使用条件边
                if node.next_nodes:
                    # 创建路由映射
                    route_map = {next_id: next_id for next_id in node.next_nodes}
                    # 添加 END 作为可能的路由目标
                    route_map["END"] = END
                    
                    graph.add_conditional_edges(
                        node.id,
                        self._create_condition_router(node, node_map),
                        route_map
                    )
            else:
                # 普通节点使用普通边
                if node.next_nodes:
                    for next_id in node.next_nodes:
                        if next_id == "END":
                            graph.add_edge(node.id, END)
                        else:
                            graph.add_edge(node.id, next_id)
                else:
                    # 如果没有下一个节点，连接到 END
                    graph.add_edge(node.id, END)
        
        # 设置入口点
        graph.set_entry_point(workflow_def.start_node)
        
        logger.info(
            "工作流图创建完成",
            extra={"workflow_id": workflow_def.id}
        )
        
        return graph.compile()
    
    def _create_agent_node(self, node: WorkflowNode) -> Callable:
        """
        创建 Agent 节点
        
        Args:
            node: 工作流节点定义
            
        Returns:
            节点执行函数
        """
        async def agent_node(state: WorkflowState) -> WorkflowState:
            """Agent 节点执行函数"""
            logger.info(
                f"执行 Agent 节点: {node.id}",
                extra={"node_config": node.config}
            )
            
            # 获取 Agent ID
            agent_id = node.config.get("agent_id")
            if not agent_id:
                error_msg = f"Agent 节点 {node.id} 缺少 agent_id 配置"
                logger.error(error_msg)
                state["execution_log"] = state.get("execution_log", []) + [f"ERROR: {error_msg}"]
                state["current_node"] = node.id
                return state
            
            # 获取 Agent 配置
            agent_config = self.agent_config_manager.get_agent(agent_id)
            if not agent_config:
                error_msg = f"Agent {agent_id} 不存在"
                logger.error(error_msg)
                state["execution_log"] = state.get("execution_log", []) + [f"ERROR: {error_msg}"]
                state["current_node"] = node.id
                return state
            
            # 获取输入数据
            input_from = node.config.get("input_from", "input")
            if input_from == "input":
                input_text = state["input"]
            else:
                input_text = state["node_outputs"].get(input_from, "")
            
            # 创建临时会话ID
            session_id = f"workflow_{node.id}_{int(time.time())}"
            
            try:
                # 调用对话引擎处理消息
                response = await self.conversation_engine.process_message(
                    session_id=session_id,
                    user_message=input_text,
                    agent_config=agent_config
                )
                
                # 保存输出
                state["node_outputs"][node.id] = response
                state["execution_log"] = state.get("execution_log", []) + [
                    f"Agent 节点 {node.id} 执行成功: {response[:100]}..."
                ]
                
                logger.info(
                    f"Agent 节点 {node.id} 执行成功",
                    extra={"response_length": len(response)}
                )
                
            except Exception as e:
                error_msg = f"Agent 节点 {node.id} 执行失败: {str(e)}"
                logger.error(error_msg, exc_info=True)
                state["execution_log"] = state.get("execution_log", []) + [f"ERROR: {error_msg}"]
                state["node_outputs"][node.id] = f"Error: {str(e)}"
            
            state["current_node"] = node.id
            return state
        
        return agent_node
    
    def _create_condition_node(self, node: WorkflowNode) -> Callable:
        """
        创建条件判断节点
        
        Args:
            node: 工作流节点定义
            
        Returns:
            节点执行函数
        """
        async def condition_node(state: WorkflowState) -> WorkflowState:
            """条件节点执行函数"""
            logger.info(
                f"执行条件节点: {node.id}",
                extra={"node_config": node.config}
            )
            
            # 条件节点主要用于路由，实际的条件判断在路由器中进行
            state["current_node"] = node.id
            state["execution_log"] = state.get("execution_log", []) + [f"条件节点 {node.id} 评估中..."]
            
            return state
        
        return condition_node
    
    def _create_tool_node(self, node: WorkflowNode) -> Callable:
        """
        创建工具调用节点
        
        Args:
            node: 工作流节点定义
            
        Returns:
            节点执行函数
        """
        async def tool_node(state: WorkflowState) -> WorkflowState:
            """工具节点执行函数"""
            logger.info(
                f"执行工具节点: {node.id}",
                extra={"node_config": node.config}
            )
            
            # 获取工具名称
            tool_name = node.config.get("tool_name")
            if not tool_name:
                error_msg = f"工具节点 {node.id} 缺少 tool_name 配置"
                logger.error(error_msg)
                state["execution_log"] = state.get("execution_log", []) + [f"ERROR: {error_msg}"]
                state["current_node"] = node.id
                return state
            
            # 获取工具参数
            parameters = node.config.get("parameters", {})
            
            # 支持从前一个节点的输出中获取参数
            if "input_from" in node.config:
                input_from = node.config["input_from"]
                input_value = state["node_outputs"].get(input_from, "")
                # 将输入值添加到参数中
                param_name = node.config.get("input_param_name", "input")
                parameters[param_name] = input_value
            
            try:
                # 执行工具
                result = await self.tool_manager.execute_tool(
                    tool_name=tool_name,
                    parameters=parameters
                )
                
                # 保存输出
                state["node_outputs"][node.id] = result
                state["execution_log"] = state.get("execution_log", []) + [
                    f"工具节点 {node.id} 执行成功: {str(result)[:100]}..."
                ]
                
                logger.info(
                    f"工具节点 {node.id} 执行成功",
                    extra={"tool_name": tool_name, "result": str(result)[:100]}
                )
                
            except Exception as e:
                error_msg = f"工具节点 {node.id} 执行失败: {str(e)}"
                logger.error(error_msg, exc_info=True)
                state["execution_log"] = state.get("execution_log", []) + [f"ERROR: {error_msg}"]
                state["node_outputs"][node.id] = f"Error: {str(e)}"
            
            state["current_node"] = node.id
            return state
        
        return tool_node
    
    def _create_condition_router(
        self,
        node: WorkflowNode,
        node_map: Dict[str, WorkflowNode]
    ) -> Callable:
        """
        创建条件路由器
        
        Args:
            node: 条件节点定义
            node_map: 节点ID到节点对象的映射
            
        Returns:
            路由函数
        """
        def router(state: WorkflowState) -> str:
            """条件路由函数"""
            logger.info(
                f"评估条件节点 {node.id} 的路由",
                extra={"node_config": node.config}
            )
            
            # 获取条件配置
            condition_type = node.config.get("condition_type", "contains")
            condition_value = node.config.get("condition_value", "")
            input_from = node.config.get("input_from", "input")
            
            # 获取要评估的值
            if input_from == "input":
                eval_value = state["input"]
            else:
                eval_value = str(state["node_outputs"].get(input_from, ""))
            
            # 评估条件
            result = False
            if condition_type == "contains":
                result = condition_value.lower() in eval_value.lower()
            elif condition_type == "equals":
                result = eval_value.lower() == condition_value.lower()
            elif condition_type == "not_empty":
                result = bool(eval_value.strip())
            elif condition_type == "empty":
                result = not bool(eval_value.strip())
            else:
                logger.warning(
                    f"未知条件类型: {condition_type}",
                    extra={"node_id": node.id}
                )
            
            # 根据条件结果选择下一个节点
            if result:
                next_node = node.config.get("true_node", node.next_nodes[0] if node.next_nodes else "END")
            else:
                next_node = node.config.get("false_node", node.next_nodes[1] if len(node.next_nodes) > 1 else "END")
            
            logger.info(
                f"条件评估结果: {result}, 路由到: {next_node}",
                extra={
                    "node_id": node.id,
                    "condition_type": condition_type,
                    "eval_value": eval_value[:100]
                }
            )
            
            state["execution_log"] = state.get("execution_log", []) + [
                f"条件节点 {node.id} 评估结果: {result}, 路由到: {next_node}"
            ]
            
            return next_node
        
        return router
    
    async def execute_workflow(
        self,
        workflow_def: WorkflowDefinition,
        input_data: str
    ) -> Dict[str, Any]:
        """
        执行工作流
        
        Args:
            workflow_def: 工作流定义
            input_data: 输入数据
            
        Returns:
            工作流执行结果，包含所有节点输出和执行日志
        """
        logger.info(
            "开始执行工作流",
            extra={
                "workflow_id": workflow_def.id,
                "workflow_name": workflow_def.name,
                "input_length": len(input_data)
            }
        )
        
        # 创建工作流图
        graph = self.create_graph(workflow_def)
        
        # 初始化状态
        initial_state: WorkflowState = {
            "input": input_data,
            "current_node": workflow_def.start_node,
            "node_outputs": {},
            "final_output": "",
            "execution_log": [f"工作流开始执行: {workflow_def.name}"]
        }
        
        try:
            # 执行工作流
            result = await graph.ainvoke(initial_state)
            
            # 设置最终输出（使用最后一个节点的输出）
            if result["node_outputs"]:
                last_node_id = result["current_node"]
                result["final_output"] = str(result["node_outputs"].get(last_node_id, ""))
            
            result["execution_log"] = result.get("execution_log", []) + ["工作流执行完成"]
            
            logger.info(
                "工作流执行完成",
                extra={
                    "workflow_id": workflow_def.id,
                    "num_nodes_executed": len(result["node_outputs"])
                }
            )
            
            return result
            
        except Exception as e:
            error_msg = f"工作流执行失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            return {
                "input": input_data,
                "current_node": initial_state["current_node"],
                "node_outputs": {},
                "final_output": "",
                "execution_log": [
                    f"工作流开始执行: {workflow_def.name}",
                    f"ERROR: {error_msg}"
                ]
            }

    async def save_workflow(self, workflow_def: WorkflowDefinition) -> WorkflowDefinition:
        """Save a workflow definition to the database."""
        from src.database.models import WorkflowModel
        
        # Convert nodes to dict for JSON storage
        nodes_data = [node.model_dump() for node in workflow_def.nodes]
        
        db_workflow = WorkflowModel(
            id=workflow_def.id,
            name=workflow_def.name,
            description=workflow_def.description,
            nodes=nodes_data,
            start_node=workflow_def.start_node,
            created_at=datetime.fromtimestamp(workflow_def.created_at)
        )
        
        self.db.add(db_workflow)
        self.db.commit()
        
        return workflow_def
    
    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        """Get a workflow definition by ID."""
        from src.database.models import WorkflowModel
        
        db_workflow = self.db.query(WorkflowModel).filter_by(id=workflow_id).first()
        
        if db_workflow is None:
            return None
        
        # Convert nodes from dict to WorkflowNode objects
        nodes = [WorkflowNode(**node_data) for node_data in db_workflow.nodes]
        
        return WorkflowDefinition(
            id=db_workflow.id,
            name=db_workflow.name,
            description=db_workflow.description,
            nodes=nodes,
            start_node=db_workflow.start_node,
            created_at=db_workflow.created_at.timestamp()
        )
    
    async def list_workflows(self) -> List[WorkflowDefinition]:
        """List all workflow definitions."""
        from src.database.models import WorkflowModel
        
        db_workflows = self.db.query(WorkflowModel).all()
        
        workflows = []
        for db_workflow in db_workflows:
            nodes = [WorkflowNode(**node_data) for node_data in db_workflow.nodes]
            workflow = WorkflowDefinition(
                id=db_workflow.id,
                name=db_workflow.name,
                description=db_workflow.description,
                nodes=nodes,
                start_node=db_workflow.start_node,
                created_at=db_workflow.created_at.timestamp()
            )
            workflows.append(workflow)
        
        return workflows
