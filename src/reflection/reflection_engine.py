"""反思引擎实现"""
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage
from src.llm.llm_client import LLMClient, LLMAPIError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ReflectionRecord(BaseModel):
    """反思记录"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task: str = Field(..., description="任务描述")
    execution_result: Dict[str, Any] = Field(..., description="执行结果")
    success_score: float = Field(..., ge=0.0, le=1.0, description="成功程度评分 (0-1)")
    identified_issues: List[str] = Field(default_factory=list, description="识别的问题")
    improvement_suggestions: List[str] = Field(default_factory=list, description="改进建议")
    timestamp: float = Field(default_factory=lambda: datetime.now().timestamp())
    effectiveness_score: float = Field(default=0.0, ge=0.0, le=1.0, description="改进建议有效性评分")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="额外元数据")


class ReflectionEngine:
    """反思引擎"""
    
    def __init__(self, llm_client: LLMClient, memory_system: Optional[Any] = None):
        """
        初始化反思引擎
        
        Args:
            llm_client: LLM 客户端
            memory_system: 记忆系统（可选）
        """
        self.llm = llm_client
        self.memory = memory_system
        self.reflections: Dict[str, ReflectionRecord] = {}
        
        logger.info("反思引擎初始化完成")
    
    async def reflect_on_task(
        self,
        task: str,
        execution_result: Dict[str, Any]
    ) -> ReflectionRecord:
        """
        对任务执行进行反思
        
        验证需求: 7.1, 7.2, 7.3
        
        Args:
            task: 任务描述
            execution_result: 执行结果
            
        Returns:
            反思记录
            
        Raises:
            LLMAPIError: LLM 调用失败
        """
        logger.info(
            "开始任务反思",
            extra={
                "task": task[:100],
                "result_keys": list(execution_result.keys())
            }
        )
        
        # 构建反思提示词
        system_prompt = """你是一个 AI Agent 反思分析专家。你的任务是分析 Agent 执行任务的结果，识别问题并提供改进建议。

请按照以下格式返回 JSON：
{
    "success_score": 0.0-1.0,
    "identified_issues": ["问题1", "问题2", ...],
    "improvement_suggestions": ["建议1", "建议2", ...]
}

评估标准：
1. 任务完成的成功程度（0-1分）
2. 执行过程中的错误和低效环节
3. 具体的改进建议"""

        user_prompt = f"""请分析以下任务的执行结果：

任务：{task}

执行结果：
{json.dumps(execution_result, ensure_ascii=False, indent=2)}

请提供：
1. 成功程度评分（0-1）
2. 识别的问题列表
3. 改进建议列表"""

        try:
            # 调用 LLM 进行反思分析
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = await self.llm.chat(messages, temperature=0.3)
            
            # 解析 LLM 响应
            reflection_data = self._parse_reflection_response(response.content)
            
            # 创建反思记录
            reflection = ReflectionRecord(
                task=task,
                execution_result=execution_result,
                success_score=reflection_data["success_score"],
                identified_issues=reflection_data["identified_issues"],
                improvement_suggestions=reflection_data["improvement_suggestions"]
            )
            
            # 存储反思记录
            self.reflections[reflection.id] = reflection
            
            # 存储到记忆系统
            if self.memory:
                await self._store_to_memory(reflection)
            
            logger.info(
                "任务反思完成",
                extra={
                    "reflection_id": reflection.id,
                    "success_score": reflection.success_score,
                    "num_issues": len(reflection.identified_issues),
                    "num_suggestions": len(reflection.improvement_suggestions)
                }
            )
            
            return reflection
            
        except Exception as e:
            logger.error(
                "任务反思失败",
                extra={
                    "task": task[:100],
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise
    
    async def retrieve_relevant_reflections(
        self,
        task: str,
        top_k: int = 3
    ) -> List[ReflectionRecord]:
        """
        检索相关的历史反思
        
        验证需求: 7.4
        
        Args:
            task: 任务描述
            top_k: 返回的最大记录数
            
        Returns:
            相关反思记录列表
        """
        logger.debug(
            "检索历史反思",
            extra={
                "task": task[:100],
                "top_k": top_k
            }
        )
        
        # 如果有记忆系统，使用向量检索
        if self.memory:
            try:
                memories = await self.memory.retrieve_relevant_memories(
                    query=task,
                    session_id="reflection",
                    top_k=top_k
                )
                
                # 从记忆中提取反思记录
                reflections = []
                for memory in memories:
                    if memory.metadata.get("type") == "reflection":
                        reflection_id = memory.metadata.get("reflection_id")
                        if reflection_id and reflection_id in self.reflections:
                            reflections.append(self.reflections[reflection_id])
                
                logger.info(
                    "从记忆系统检索到历史反思",
                    extra={"count": len(reflections)}
                )
                
                return reflections
                
            except Exception as e:
                logger.warning(
                    "从记忆系统检索失败，使用简单匹配",
                    extra={"error": str(e)}
                )
        
        # 简单的关键词匹配（备用方案）
        task_lower = task.lower()
        scored_reflections = []
        
        for reflection in self.reflections.values():
            # 计算相似度（简单的关键词匹配）
            reflection_task_lower = reflection.task.lower()
            common_words = set(task_lower.split()) & set(reflection_task_lower.split())
            score = len(common_words) / max(len(task_lower.split()), 1)
            
            if score > 0:
                scored_reflections.append((score, reflection))
        
        # 按相似度排序并返回 top_k
        scored_reflections.sort(key=lambda x: x[0], reverse=True)
        results = [r for _, r in scored_reflections[:top_k]]
        
        logger.info(
            "使用简单匹配检索到历史反思",
            extra={"count": len(results)}
        )
        
        return results
    
    async def update_suggestion_effectiveness(
        self,
        reflection_id: str,
        effectiveness_score: float
    ):
        """
        更新改进建议的有效性评分
        
        验证需求: 7.6, 7.7
        
        Args:
            reflection_id: 反思记录ID
            effectiveness_score: 有效性评分 (0-1)
            
        Raises:
            ValueError: 反思记录不存在或评分无效
        """
        if reflection_id not in self.reflections:
            raise ValueError(f"Reflection record not found: {reflection_id}")
        
        if not 0.0 <= effectiveness_score <= 1.0:
            raise ValueError(f"Effectiveness score must be between 0 and 1, got {effectiveness_score}")
        
        reflection = self.reflections[reflection_id]
        old_score = reflection.effectiveness_score
        reflection.effectiveness_score = effectiveness_score
        
        logger.info(
            "更新改进建议有效性评分",
            extra={
                "reflection_id": reflection_id,
                "old_score": old_score,
                "new_score": effectiveness_score,
                "priority_increased": effectiveness_score > old_score
            }
        )
        
        # 如果有记忆系统，更新记忆中的评分
        if self.memory:
            try:
                await self._update_memory_effectiveness(reflection_id, effectiveness_score)
            except Exception as e:
                logger.warning(
                    "更新记忆系统中的有效性评分失败",
                    extra={"error": str(e)}
                )
    
    def get_reflection(self, reflection_id: str) -> Optional[ReflectionRecord]:
        """
        获取反思记录
        
        验证需求: 7.8
        
        Args:
            reflection_id: 反思记录ID
            
        Returns:
            反思记录，如果不存在则返回 None
        """
        return self.reflections.get(reflection_id)
    
    def list_reflections(
        self,
        task_query: Optional[str] = None,
        min_success_score: Optional[float] = None,
        limit: int = 100
    ) -> List[ReflectionRecord]:
        """
        列出反思记录
        
        验证需求: 7.8
        
        Args:
            task_query: 任务查询字符串（可选）
            min_success_score: 最小成功评分（可选）
            limit: 返回的最大记录数
            
        Returns:
            反思记录列表
        """
        results = []
        
        for reflection in self.reflections.values():
            # 应用过滤条件
            if task_query and task_query.lower() not in reflection.task.lower():
                continue
            
            if min_success_score is not None and reflection.success_score < min_success_score:
                continue
            
            results.append(reflection)
        
        # 按时间戳降序排序
        results.sort(key=lambda r: r.timestamp, reverse=True)
        
        logger.debug(
            "列出反思记录",
            extra={
                "total_count": len(results),
                "limit": limit,
                "task_query": task_query,
                "min_success_score": min_success_score
            }
        )
        
        return results[:limit]
    
    def _parse_reflection_response(self, response_content: str) -> Dict[str, Any]:
        """
        解析 LLM 返回的反思结果
        
        Args:
            response_content: LLM 响应内容
            
        Returns:
            解析后的反思数据
            
        Raises:
            ValueError: 解析失败
        """
        try:
            # 尝试提取 JSON
            content = response_content.strip()
            
            # 如果响应包含 markdown 代码块，提取其中的 JSON
            if "```json" in content:
                start = content.find("```json") + 7
                end = content.find("```", start)
                content = content[start:end].strip()
            elif "```" in content:
                start = content.find("```") + 3
                end = content.find("```", start)
                content = content[start:end].strip()
            
            # 解析 JSON
            data = json.loads(content)
            
            # 验证必需字段
            if "success_score" not in data:
                raise ValueError("Missing 'success_score' field")
            if "identified_issues" not in data:
                data["identified_issues"] = []
            if "improvement_suggestions" not in data:
                data["improvement_suggestions"] = []
            
            # 验证 success_score 范围
            success_score = float(data["success_score"])
            if not 0.0 <= success_score <= 1.0:
                logger.warning(
                    f"Success score {success_score} out of range, clamping to [0, 1]"
                )
                success_score = max(0.0, min(1.0, success_score))
            
            data["success_score"] = success_score
            
            return data
            
        except json.JSONDecodeError as e:
            logger.error(
                "解析反思响应失败",
                extra={
                    "error": str(e),
                    "response_preview": response_content[:200]
                }
            )
            # 返回默认值
            return {
                "success_score": 0.5,
                "identified_issues": ["无法解析 LLM 响应"],
                "improvement_suggestions": ["请检查 LLM 响应格式"]
            }
        except Exception as e:
            logger.error(
                "处理反思响应时出错",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise ValueError(f"Failed to parse reflection response: {str(e)}")
    
    async def _store_to_memory(self, reflection: ReflectionRecord):
        """
        将反思记录存储到记忆系统
        
        验证需求: 7.3
        
        Args:
            reflection: 反思记录
        """
        try:
            # 构建记忆内容
            memory_content = f"""任务反思记录

任务: {reflection.task}

成功评分: {reflection.success_score}

识别的问题:
{chr(10).join(f"- {issue}" for issue in reflection.identified_issues)}

改进建议:
{chr(10).join(f"- {suggestion}" for suggestion in reflection.improvement_suggestions)}
"""
            
            # 存储到记忆系统
            await self.memory.add_long_term_memory(
                session_id="reflection",
                content=memory_content,
                memory_type="reflection",
                metadata={
                    "type": "reflection",
                    "reflection_id": reflection.id,
                    "task": reflection.task,
                    "success_score": reflection.success_score,
                    "timestamp": reflection.timestamp
                }
            )
            
            logger.debug(
                "反思记录已存储到记忆系统",
                extra={"reflection_id": reflection.id}
            )
            
        except Exception as e:
            logger.error(
                "存储反思记录到记忆系统失败",
                extra={
                    "reflection_id": reflection.id,
                    "error": str(e)
                }
            )
            # 不抛出异常，因为这不是关键错误
    
    async def _update_memory_effectiveness(
        self,
        reflection_id: str,
        effectiveness_score: float
    ):
        """
        更新记忆系统中的有效性评分
        
        Args:
            reflection_id: 反思记录ID
            effectiveness_score: 有效性评分
        """
        # 这里需要记忆系统支持更新操作
        # 如果记忆系统不支持，可以记录日志
        logger.debug(
            "尝试更新记忆系统中的有效性评分",
            extra={
                "reflection_id": reflection_id,
                "effectiveness_score": effectiveness_score
            }
        )
        # TODO: 实现记忆系统的更新逻辑

    async def get_all_reflections(self, limit: int = 100) -> List[ReflectionRecord]:
        """Get all reflection records."""
        reflections = self.list_reflections(limit=limit)
        return reflections
