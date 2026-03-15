"""
多 Agent 协作管理器

使用 LangGraph StateGraph 实现多 Agent 协作工作流。
"""

import uuid
import time
from typing import Dict, Any, List, Annotated, Sequence, Optional
from typing_extensions import TypedDict
import operator

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END

from src.conversation.conversation_engine import ConversationEngine
from src.agent.agent_config import AgentConfig


class CollaborationState(TypedDict):
    """协作状态
    
    用于在 LangGraph 工作流中传递状态信息。
    """
    messages: Annotated[Sequence[BaseMessage], operator.add]
    current_agent: str
    task_result: Dict[str, Any]
    next_agent: str


class AgentNode:
    """Agent 节点
    
    封装 Agent 的执行逻辑，用于 LangGraph 工作流。
    """
    
    def __init__(
        self,
        agent_id: str,
        role: str,
        description: str,
        conversation_engine: ConversationEngine
    ):
        """初始化 Agent 节点
        
        Args:
            agent_id: Agent 唯一标识符
            role: Agent 角色
            description: Agent 职责描述
            conversation_engine: 对话引擎实例
        """
        self.agent_id = agent_id
        self.role = role
        self.description = description
        self.engine = conversation_engine
    
    async def __call__(self, state: CollaborationState) -> CollaborationState:
        """执行 Agent 任务
        
        Args:
            state: 当前协作状态
            
        Returns:
            更新后的协作状态
        """
        # 获取最后一条消息作为输入
        last_message = state["messages"][-1] if state["messages"] else None
        if not last_message:
            return state
        
        # 创建会话并处理消息
        session_id = f"collab_{self.agent_id}_{int(time.time())}"
        
        # 获取 Agent 配置
        from src.agent.agent_config import AgentConfigManager
        from src.database.connection import get_db_session
        
        with get_db_session() as db:
            config_manager = AgentConfigManager(db)
            agent_config = config_manager.get_agent(self.agent_id)
            
            if not agent_config:
                # 如果找不到配置，返回错误消息
                error_msg = AIMessage(
                    content=f"Error: Agent {self.agent_id} not found"
                )
                return {
                    **state,
                    "messages": [error_msg],
                    "current_agent": self.agent_id,
                    "task_result": {"error": "Agent not found"}
                }
        
        # 处理消息
        response = await self.engine.process_message(
            session_id=session_id,
            user_message=last_message.content,
            agent_config=agent_config
        )
        
        # 创建响应消息
        response_message = AIMessage(
            content=response,
            additional_kwargs={"agent_id": self.agent_id, "role": self.role}
        )
        
        # 更新状态
        return {
            **state,
            "messages": [response_message],
            "current_agent": self.agent_id,
            "task_result": {
                "agent_id": self.agent_id,
                "role": self.role,
                "response": response
            }
        }


class CollaborationManager:
    """协作管理器
    
    管理多个 Agent 之间的协作，包括：
    - Agent 注册和角色管理
    - Agent 间消息传递
    - 任务路由逻辑
    - 协作历史记录
    - 协作超时控制
    """
    
    def __init__(self, conversation_engine: ConversationEngine):
        """初始化协作管理器
        
        Args:
            conversation_engine: 对话引擎实例
        """
        self.engine = conversation_engine
        self.agents: Dict[str, AgentNode] = {}
        self.message_queues: Dict[str, List[BaseMessage]] = {}
        self.collaboration_history: List[Dict[str, Any]] = []
        self.collaboration_timeout = 300  # 5分钟（秒）
    
    def register_agent(
        self,
        agent_id: str,
        role: str,
        description: str
    ) -> None:
        """注册协作 Agent
        
        Args:
            agent_id: Agent 唯一标识符
            role: Agent 角色
            description: Agent 职责描述
            
        Raises:
            ValueError: 如果 agent_id 已存在
        """
        if agent_id in self.agents:
            raise ValueError(f"Agent {agent_id} already registered")
        
        agent_node = AgentNode(
            agent_id=agent_id,
            role=role,
            description=description,
            conversation_engine=self.engine
        )
        self.agents[agent_id] = agent_node
        self.message_queues[agent_id] = []
    
    def unregister_agent(self, agent_id: str) -> bool:
        """注销 Agent
        
        Args:
            agent_id: Agent 唯一标识符
            
        Returns:
            是否成功注销
        """
        if agent_id not in self.agents:
            return False
        
        del self.agents[agent_id]
        if agent_id in self.message_queues:
            del self.message_queues[agent_id]
        
        return True
    
    def get_agent(self, agent_id: str) -> Optional[AgentNode]:
        """获取 Agent 节点
        
        Args:
            agent_id: Agent 唯一标识符
            
        Returns:
            Agent 节点，如果不存在则返回 None
        """
        return self.agents.get(agent_id)
    
    def list_agents(self) -> List[Dict[str, str]]:
        """列出所有注册的 Agent
        
        Returns:
            Agent 信息列表
        """
        return [
            {
                "agent_id": agent.agent_id,
                "role": agent.role,
                "description": agent.description
            }
            for agent in self.agents.values()
        ]
    
    async def send_message(
        self,
        from_agent: str,
        to_agent: str,
        message: BaseMessage
    ) -> None:
        """Agent 间发送消息
        
        Args:
            from_agent: 发送方 Agent ID
            to_agent: 接收方 Agent ID
            message: 消息内容
            
        Raises:
            ValueError: 如果接收方 Agent 不存在
        """
        if to_agent not in self.agents:
            raise ValueError(f"Agent {to_agent} not found")
        
        # 添加发送方信息到消息
        if isinstance(message, (HumanMessage, AIMessage)):
            message.additional_kwargs = message.additional_kwargs or {}
            message.additional_kwargs["from_agent"] = from_agent
        
        # 将消息添加到接收方的消息队列
        self.message_queues[to_agent].append(message)
        
        # 记录到协作历史
        self.collaboration_history.append({
            "timestamp": time.time(),
            "from_agent": from_agent,
            "to_agent": to_agent,
            "message": message.content,
            "type": "message"
        })
    
    def get_messages(self, agent_id: str) -> List[BaseMessage]:
        """获取 Agent 的消息队列
        
        Args:
            agent_id: Agent 唯一标识符
            
        Returns:
            消息列表
        """
        return self.message_queues.get(agent_id, [])
    
    def clear_messages(self, agent_id: str) -> None:
        """清空 Agent 的消息队列
        
        Args:
            agent_id: Agent 唯一标识符
        """
        if agent_id in self.message_queues:
            self.message_queues[agent_id] = []
    
    def _route_to_agent(self, state: CollaborationState) -> str:
        """根据任务类型路由到合适的 Agent
        
        Args:
            state: 当前协作状态
            
        Returns:
            下一个 Agent 的 ID
        """
        # 如果状态中指定了下一个 Agent，直接返回
        if state.get("next_agent"):
            return state["next_agent"]
        
        # 简单的轮询策略：选择第一个可用的 Agent
        if self.agents:
            return list(self.agents.keys())[0]
        
        return END
    
    def create_collaboration_graph(
        self,
        workflow_config: Optional[Dict[str, Any]] = None
    ) -> StateGraph:
        """创建协作工作流图
        
        Args:
            workflow_config: 工作流配置（可选）
            
        Returns:
            编译后的 StateGraph
        """
        graph = StateGraph(CollaborationState)
        
        # 添加 Agent 节点
        for agent_id, agent_node in self.agents.items():
            graph.add_node(agent_id, agent_node)
        
        # 添加监督者节点（用于路由）
        def supervisor(state: CollaborationState) -> CollaborationState:
            """监督者节点，负责路由决策"""
            return state
        
        graph.add_node("supervisor", supervisor)
        
        # 设置入口点
        graph.set_entry_point("supervisor")
        
        # 添加条件边：从监督者路由到各个 Agent
        if self.agents:
            graph.add_conditional_edges(
                "supervisor",
                self._route_to_agent,
                {agent_id: agent_id for agent_id in self.agents.keys()}
            )
            
            # 从各个 Agent 返回到监督者或结束
            for agent_id in self.agents.keys():
                graph.add_edge(agent_id, END)
        else:
            # 如果没有 Agent，直接结束
            graph.add_edge("supervisor", END)
        
        return graph.compile()
    
    async def execute_collaboration(
        self,
        task: str,
        initial_agent: Optional[str] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """执行协作任务
        
        Args:
            task: 任务描述
            initial_agent: 初始 Agent ID（可选）
            timeout: 超时时间（秒），默认使用 collaboration_timeout
            
        Returns:
            协作结果
            
        Raises:
            TimeoutError: 如果执行超时
            ValueError: 如果没有注册的 Agent
        """
        if not self.agents:
            raise ValueError("No agents registered")
        
        timeout = timeout or self.collaboration_timeout
        start_time = time.time()
        
        # 创建工作流图
        graph = self.create_collaboration_graph()
        
        # 设置初始状态
        initial_state = CollaborationState(
            messages=[HumanMessage(content=task)],
            current_agent="supervisor",
            task_result={},
            next_agent=initial_agent or list(self.agents.keys())[0]
        )
        
        # 记录协作开始
        collaboration_id = str(uuid.uuid4())
        self.collaboration_history.append({
            "collaboration_id": collaboration_id,
            "timestamp": start_time,
            "task": task,
            "type": "start"
        })
        
        try:
            # 执行工作流（带超时检查）
            result = await graph.ainvoke(initial_state)
            
            # 检查是否超时
            elapsed_time = time.time() - start_time
            if elapsed_time > timeout:
                raise TimeoutError(
                    f"Collaboration timeout after {elapsed_time:.2f} seconds"
                )
            
            # 记录协作完成
            self.collaboration_history.append({
                "collaboration_id": collaboration_id,
                "timestamp": time.time(),
                "elapsed_time": elapsed_time,
                "result": result.get("task_result"),
                "type": "complete"
            })
            
            return {
                "collaboration_id": collaboration_id,
                "task": task,
                "result": result.get("task_result"),
                "messages": result.get("messages", []),
                "elapsed_time": elapsed_time
            }
            
        except Exception as e:
            # 记录协作失败
            self.collaboration_history.append({
                "collaboration_id": collaboration_id,
                "timestamp": time.time(),
                "error": str(e),
                "type": "error"
            })
            raise
    
    def get_collaboration_history(
        self,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取协作历史记录
        
        Args:
            limit: 返回记录数量限制（可选）
            
        Returns:
            协作历史记录列表
        """
        if limit:
            return self.collaboration_history[-limit:]
        return self.collaboration_history.copy()
    
    def clear_collaboration_history(self) -> None:
        """清空协作历史记录"""
        self.collaboration_history = []
