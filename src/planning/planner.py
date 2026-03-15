"""Planner module for task decomposition and execution planning."""

import json
import uuid
from datetime import datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage


class SubTask(BaseModel):
    """子任务数据类"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str
    expected_output: str
    dependencies: List[str] = Field(default_factory=list)
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Any] = None
    estimated_time: int = 0  # 秒


class ExecutionPlan(BaseModel):
    """执行计划数据类"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task: str
    sub_tasks: List[SubTask]
    execution_order: List[str]
    total_estimated_time: int
    status: str = "pending"
    created_at: float = Field(default_factory=lambda: datetime.now().timestamp())


class Planner:
    """规划器 - 负责任务分解和执行计划生成"""
    
    def __init__(self, llm_client: ChatOpenAI):
        """
        初始化规划器
        
        Args:
            llm_client: LLM 客户端用于任务分解
        """
        self.llm = llm_client
    
    async def create_plan(self, task: str) -> ExecutionPlan:
        """
        创建执行计划
        
        Args:
            task: 要分解的任务描述
            
        Returns:
            ExecutionPlan: 生成的执行计划
        """
        # 使用 LLM 分解任务
        prompt = f"""
将以下任务分解为多个子任务。请返回JSON格式的子任务列表。

任务：{task}

请返回一个JSON对象，包含 "sub_tasks" 数组，每个子任务包含：
- description: 子任务描述（字符串）
- expected_output: 预期输出（字符串）
- dependencies: 依赖的子任务索引列表（整数数组，从0开始）
- estimated_time: 预估执行时间（整数，单位：秒）

示例格式：
{{
  "sub_tasks": [
    {{
      "description": "分析需求",
      "expected_output": "需求文档",
      "dependencies": [],
      "estimated_time": 300
    }},
    {{
      "description": "设计方案",
      "expected_output": "设计文档",
      "dependencies": [0],
      "estimated_time": 600
    }}
  ]
}}
"""
        
        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        sub_tasks = self._parse_subtasks(response.content)
        execution_order = self._determine_execution_order(sub_tasks)
        
        plan = ExecutionPlan(
            task=task,
            sub_tasks=sub_tasks,
            execution_order=execution_order,
            total_estimated_time=sum(st.estimated_time for st in sub_tasks)
        )
        
        # Store plan for later retrieval
        await self._store_plan(plan)
        
        return plan
    
    async def execute_plan(
        self,
        plan: ExecutionPlan,
        conversation_engine: Any
    ) -> Dict[str, Any]:
        """
        执行计划
        
        Args:
            plan: 要执行的计划
            conversation_engine: 对话引擎用于执行子任务
            
        Returns:
            Dict[str, Any]: 执行结果字典，键为任务ID，值为结果
        """
        results = {}
        
        for task_id in plan.execution_order:
            sub_task = self._get_subtask(plan, task_id)
            
            # 检查依赖是否完成
            if not self._dependencies_completed(sub_task, results):
                # 尝试重新规划
                plan = await self.replan(plan, task_id)
                continue
            
            # 执行子任务
            try:
                sub_task.status = "running"
                result = await self._execute_subtask(sub_task, conversation_engine)
                sub_task.status = "completed"
                sub_task.result = result
                results[task_id] = result
            except Exception as e:
                sub_task.status = "failed"
                # 尝试重新规划
                plan = await self.replan(plan, task_id)
        
        return results
    
    async def replan(self, plan: ExecutionPlan, failed_task_id: str) -> ExecutionPlan:
        """
        重新规划
        
        Args:
            plan: 当前计划
            failed_task_id: 失败的任务ID
            
        Returns:
            ExecutionPlan: 调整后的计划
        """
        # 获取失败的任务
        failed_task = self._get_subtask(plan, failed_task_id)
        
        # 使用 LLM 重新规划
        prompt = f"""
原始任务：{plan.task}

子任务 "{failed_task.description}" 执行失败。

当前计划：
{json.dumps([{"id": st.id, "description": st.description, "status": st.status} for st in plan.sub_tasks], ensure_ascii=False, indent=2)}

请调整计划，返回JSON格式的新子任务列表（从失败任务开始）。

格式要求同之前。
"""
        
        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        new_subtasks = self._parse_subtasks(response.content)
        
        # 保留已完成的任务，替换失败及后续任务
        completed_tasks = [st for st in plan.sub_tasks if st.status == "completed"]
        plan.sub_tasks = completed_tasks + new_subtasks
        plan.execution_order = self._determine_execution_order(plan.sub_tasks)
        
        return plan
    
    def _determine_execution_order(self, sub_tasks: List[SubTask]) -> List[str]:
        """
        确定执行顺序（拓扑排序）
        
        Args:
            sub_tasks: 子任务列表
            
        Returns:
            List[str]: 任务ID的执行顺序
        """
        # 创建任务ID到索引的映射
        task_map = {st.id: i for i, st in enumerate(sub_tasks)}
        
        # 计算入度
        in_degree = {st.id: 0 for st in sub_tasks}
        for st in sub_tasks:
            for dep_id in st.dependencies:
                if dep_id in in_degree:
                    in_degree[st.id] += 1
        
        # 拓扑排序
        queue = [task_id for task_id, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            current_id = queue.pop(0)
            result.append(current_id)
            
            # 找到依赖当前任务的任务
            for st in sub_tasks:
                if current_id in st.dependencies:
                    in_degree[st.id] -= 1
                    if in_degree[st.id] == 0:
                        queue.append(st.id)
        
        return result
    
    def _parse_subtasks(self, llm_response: str) -> List[SubTask]:
        """
        解析 LLM 返回的子任务
        
        Args:
            llm_response: LLM 响应内容
            
        Returns:
            List[SubTask]: 解析后的子任务列表
        """
        try:
            # 尝试提取JSON
            content = llm_response.strip()
            
            # 如果响应包含代码块，提取JSON
            if "```json" in content:
                start = content.find("```json") + 7
                end = content.find("```", start)
                content = content[start:end].strip()
            elif "```" in content:
                start = content.find("```") + 3
                end = content.find("```", start)
                content = content[start:end].strip()
            
            data = json.loads(content)
            
            # 解析子任务
            sub_tasks = []
            for i, item in enumerate(data.get("sub_tasks", [])):
                # 创建子任务，先不设置依赖
                sub_task = SubTask(
                    description=item["description"],
                    expected_output=item["expected_output"],
                    dependencies=[],
                    estimated_time=item.get("estimated_time", 0)
                )
                sub_tasks.append(sub_task)
            
            # 第二遍处理依赖关系（将索引转换为ID）
            for i, item in enumerate(data.get("sub_tasks", [])):
                dep_indices = item.get("dependencies", [])
                sub_tasks[i].dependencies = [
                    sub_tasks[idx].id for idx in dep_indices 
                    if idx < len(sub_tasks)
                ]
            
            return sub_tasks
            
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            # 如果解析失败，返回单个任务
            return [SubTask(
                description="执行原始任务",
                expected_output="任务结果",
                dependencies=[],
                estimated_time=300
            )]
    
    def _get_subtask(self, plan: ExecutionPlan, task_id: str) -> Optional[SubTask]:
        """
        获取子任务
        
        Args:
            plan: 执行计划
            task_id: 任务ID
            
        Returns:
            Optional[SubTask]: 子任务对象，如果不存在返回None
        """
        for st in plan.sub_tasks:
            if st.id == task_id:
                return st
        return None
    
    def _dependencies_completed(
        self,
        sub_task: SubTask,
        results: Dict[str, Any]
    ) -> bool:
        """
        检查依赖是否完成
        
        Args:
            sub_task: 子任务
            results: 已完成任务的结果字典
            
        Returns:
            bool: 所有依赖是否都已完成
        """
        return all(dep_id in results for dep_id in sub_task.dependencies)
    
    async def _execute_subtask(
        self,
        sub_task: SubTask,
        conversation_engine: Any
    ) -> Any:
        """
        执行子任务
        
        Args:
            sub_task: 要执行的子任务
            conversation_engine: 对话引擎
            
        Returns:
            Any: 执行结果
        """
        # 创建临时会话执行子任务
        session_id = conversation_engine.create_session("planner-agent")
        
        try:
            # 构建提示
            prompt = f"""
请执行以下子任务：

任务描述：{sub_task.description}
预期输出：{sub_task.expected_output}

请提供详细的执行结果。
"""
            
            # 使用对话引擎处理
            from src.agent.agent_config import AgentConfig
            
            agent_config = AgentConfig(
                id="planner-agent",
                name="Planner Agent",
                description="用于执行规划任务的Agent",
                system_prompt="你是一个任务执行助手，负责完成用户分配的子任务。",
                temperature=0.7,
                max_tokens=2000,
                model_name="gpt-3.5-turbo",
                tool_ids=[],
                memory_type="buffer",
                memory_capacity=1000,
                enable_planning=False,
                enable_reflection=False,
                version=1,
                created_at=datetime.now().timestamp(),
                updated_at=datetime.now().timestamp()
            )
            
            result = await conversation_engine.process_message(
                session_id=session_id,
                user_message=prompt,
                agent_config=agent_config
            )
            
            return result
            
        finally:
            # 清理会话
            if session_id in conversation_engine.sessions:
                del conversation_engine.sessions[session_id]
    
    def _generate_id(self) -> str:
        """生成唯一ID"""
        return str(uuid.uuid4())

    async def get_plan(self, plan_id: str) -> Optional[ExecutionPlan]:
        """Get a plan by ID."""
        # For now, we'll store plans in memory
        # In a production system, this would query from database
        if not hasattr(self, '_plans'):
            self._plans = {}
        return self._plans.get(plan_id)
    
    async def _store_plan(self, plan: ExecutionPlan):
        """Store a plan for later retrieval."""
        if not hasattr(self, '_plans'):
            self._plans = {}
        self._plans[plan.id] = plan
