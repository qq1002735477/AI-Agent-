"""对话引擎实现"""

import uuid
import time
from typing import Dict, List, Optional, Any, AsyncIterator
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from sqlalchemy.orm import Session

from src.llm.llm_client import LLMClient
from src.agent.agent_config import AgentConfig
from src.tools.tool_manager import ToolManager
from src.database.models import SessionModel, MessageModel
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SessionContext(BaseModel):
    """会话上下文数据类"""
    session_id: str
    agent_id: str
    messages: List[BaseMessage] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: float
    last_active_at: float
    max_history: int = 10
    
    class Config:
        arbitrary_types_allowed = True


class ConversationEngine:
    """对话引擎实现
    
    负责处理用户输入、管理对话上下文、调用 LLM 并协调工具调用。
    """
    
    def __init__(
        self,
        llm_client: LLMClient,
        tool_manager: ToolManager,
        db_session: Session,
        memory_system: Optional[Any] = None
    ):
        """
        初始化对话引擎
        
        Args:
            llm_client: LLM 客户端
            tool_manager: 工具管理器
            db_session: 数据库会话
            memory_system: 记忆系统（可选）
        """
        self.llm_client = llm_client
        self.tool_manager = tool_manager
        self.db = db_session
        self.memory_system = memory_system
        self.sessions: Dict[str, SessionContext] = {}
        self.session_timeout = 1800  # 30分钟
        
        logger.info("对话引擎初始化完成")
    
    async def process_message(
        self,
        session_id: str,
        user_message: str,
        agent_config: AgentConfig
    ) -> str:
        """
        处理用户消息并返回响应
        
        Args:
            session_id: 会话ID
            user_message: 用户消息内容
            agent_config: Agent 配置
            
        Returns:
            AI 响应内容
        """
        logger.info(
            "处理用户消息",
            extra={
                "session_id": session_id,
                "agent_id": agent_config.id,
                "message_length": len(user_message)
            }
        )
        
        # 获取或创建会话
        session = self.get_session(session_id)
        if not session:
            session = self._create_session_context(session_id, agent_config.id)
        
        # 更新会话活跃时间
        session.last_active_at = time.time()
        
        # 添加用户消息到上下文
        user_msg = HumanMessage(content=user_message)
        session.messages.append(user_msg)
        
        # 保存用户消息到数据库
        await self._save_message(session_id, "user", user_message)
        
        # 维护上下文容量限制（保留最近10轮对话）
        self._trim_message_history(session)
        
        # 检索相关记忆（如果启用）
        relevant_memories = []
        if self.memory_system:
            try:
                relevant_memories = await self.memory_system.retrieve_relevant_memories(
                    query=user_message,
                    session_id=session_id,
                    top_k=3
                )
                logger.debug(
                    f"检索到 {len(relevant_memories)} 条相关记忆",
                    extra={"session_id": session_id}
                )
            except Exception as e:
                logger.warning(
                    f"记忆检索失败: {str(e)}",
                    extra={"session_id": session_id}
                )
        
        # 构建完整的消息列表
        messages = self._build_message_list(
            agent_config,
            session.messages,
            relevant_memories
        )
        
        # 获取 Agent 可用的工具
        tools = self.tool_manager.get_tools_for_agent(agent_config.tool_ids)
        
        # 调用 LLM（支持工具调用）
        response = await self.call_llm_with_tools(
            messages=messages,
            tools=tools if tools else None,
            agent_config=agent_config
        )
        
        # 处理工具调用
        if hasattr(response, 'tool_calls') and response.tool_calls:
            response = await self._handle_tool_calls(
                response,
                messages,
                tools,
                agent_config
            )
        
        # 提取响应内容
        response_content = response.content if hasattr(response, 'content') else str(response)
        
        # 添加 AI 响应到上下文
        session.messages.append(response)
        
        # 保存 AI 响应到数据库
        await self._save_message(session_id, "assistant", response_content)
        
        # 添加到短期记忆（如果启用）
        if self.memory_system:
            try:
                await self.memory_system.add_short_term_memory(session_id, user_msg)
                await self.memory_system.add_short_term_memory(session_id, response)
            except Exception as e:
                logger.warning(
                    f"添加短期记忆失败: {str(e)}",
                    extra={"session_id": session_id}
                )
        
        logger.info(
            "消息处理完成",
            extra={
                "session_id": session_id,
                "response_length": len(response_content)
            }
        )
        
        return response_content
    async def process_message_stream(
        self,
        session_id: str,
        user_message: str,
        agent_config: AgentConfig
    ) -> AsyncIterator[str]:
        """
        处理用户消息并返回流式响应

        Args:
            session_id: 会话 ID
            user_message: 用户消息
            agent_config: Agent 配置

        Yields:
            响应文本块
        """
        # Get or create session
        session = self.get_session(session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")

        # Update last active time
        session.last_active_at = datetime.now().timestamp()

        # Add user message to context
        user_msg = HumanMessage(content=user_message)
        session.messages.append(user_msg)

        # Save user message to database
        await self._save_message(
            session_id=session_id,
            role="user",
            content=user_message,
            metadata={}
        )

        # Trim message history if needed
        self._trim_message_history(session)

        # Get available tools
        tools = self.tool_manager.get_tools_for_agent(agent_config.tool_ids)

        # Build message list with system prompt
        messages = self._build_message_list(session, agent_config)

        # Stream LLM response
        full_response = ""
        async for chunk in self.llm_client.chat_stream(
            messages=messages,
            temperature=agent_config.temperature,
            max_tokens=agent_config.max_tokens
        ):
            full_response += chunk
            yield chunk

        # Add assistant response to context
        assistant_msg = AIMessage(content=full_response)
        session.messages.append(assistant_msg)

        # Save assistant message to database
        await self._save_message(
            session_id=session_id,
            role="assistant",
            content=full_response,
            metadata={}
        )
    
    async def call_llm_with_tools(
        self,
        messages: List[BaseMessage],
        tools: Optional[List[Any]],
        agent_config: AgentConfig
    ) -> AIMessage:
        """
        调用 LLM 并支持工具调用
        
        Args:
            messages: 消息历史
            tools: 可用工具列表
            agent_config: Agent 配置
            
        Returns:
            AI 响应消息
        """
        logger.debug(
            "调用 LLM",
            extra={
                "num_messages": len(messages),
                "has_tools": tools is not None and len(tools) > 0,
                "temperature": agent_config.temperature,
                "max_tokens": agent_config.max_tokens
            }
        )
        
        response = await self.llm_client.chat(
            messages=messages,
            tools=tools,
            temperature=agent_config.temperature,
            max_tokens=agent_config.max_tokens
        )
        
        return response
    
    async def _handle_tool_calls(
        self,
        response: AIMessage,
        messages: List[BaseMessage],
        tools: List[Any],
        agent_config: AgentConfig
    ) -> AIMessage:
        """
        处理工具调用
        
        Args:
            response: 包含工具调用的 AI 响应
            messages: 消息历史
            tools: 可用工具列表
            agent_config: Agent 配置
            
        Returns:
            最终的 AI 响应
        """
        logger.info(
            f"处理 {len(response.tool_calls)} 个工具调用",
            extra={"tool_calls": [tc.get('name', 'unknown') for tc in response.tool_calls]}
        )
        
        # 添加工具调用响应到消息历史
        messages.append(response)
        
        # 执行每个工具调用
        for tool_call in response.tool_calls:
            tool_name = tool_call.get('name')
            tool_args = tool_call.get('args', {})
            tool_call_id = tool_call.get('id', str(uuid.uuid4()))
            
            logger.debug(
                f"执行工具: {tool_name}",
                extra={"tool_args": tool_args}
            )
            
            try:
                # 执行工具
                tool_result = await self.tool_manager.execute_tool(
                    tool_name=tool_name,
                    parameters=tool_args
                )
                
                # 创建工具响应消息
                from langchain_core.messages import ToolMessage
                tool_message = ToolMessage(
                    content=str(tool_result),
                    tool_call_id=tool_call_id
                )
                messages.append(tool_message)
                
                logger.info(
                    f"工具执行成功: {tool_name}",
                    extra={"result_length": len(str(tool_result))}
                )
                
            except Exception as e:
                logger.error(
                    f"工具执行失败: {tool_name}",
                    extra={"error": str(e)}
                )
                
                # 创建错误响应消息
                from langchain_core.messages import ToolMessage
                error_message = ToolMessage(
                    content=f"Error executing tool {tool_name}: {str(e)}",
                    tool_call_id=tool_call_id
                )
                messages.append(error_message)
        
        # 再次调用 LLM 生成最终响应
        final_response = await self.call_llm_with_tools(
            messages=messages,
            tools=tools,
            agent_config=agent_config
        )
        
        return final_response
    
    def _build_message_list(
        self,
        agent_config: AgentConfig,
        session_messages: List[BaseMessage],
        relevant_memories: List[Any]
    ) -> List[BaseMessage]:
        """
        构建完整的消息列表
        
        Args:
            agent_config: Agent 配置
            session_messages: 会话消息
            relevant_memories: 相关记忆
            
        Returns:
            完整的消息列表
        """
        messages = []
        
        # 添加系统提示词
        system_content = agent_config.system_prompt
        
        # 如果有相关记忆，添加到系统提示词
        if relevant_memories:
            memory_context = "\n\n相关记忆:\n"
            for memory in relevant_memories:
                memory_content = memory.content if hasattr(memory, 'content') else str(memory)
                memory_context += f"- {memory_content}\n"
            system_content += memory_context
        
        messages.append(SystemMessage(content=system_content))
        
        # 添加会话消息
        messages.extend(session_messages)
        
        return messages
    
    def _trim_message_history(self, session: SessionContext):
        """
        维护会话上下文容量限制
        
        Args:
            session: 会话上下文
        """
        # 保留最近的 max_history 轮对话（每轮包含用户消息和AI响应）
        max_messages = session.max_history * 2
        
        if len(session.messages) > max_messages:
            # 删除最旧的消息
            messages_to_remove = len(session.messages) - max_messages
            session.messages = session.messages[messages_to_remove:]
            
            logger.debug(
                f"修剪消息历史，删除 {messages_to_remove} 条消息",
                extra={"session_id": session.session_id}
            )
    
    def get_session(self, session_id: str) -> Optional[SessionContext]:
        """
        获取会话上下文。
        先查内存，若不存在则从数据库加载并恢复到内存（避免重启后 Session not found）。
        
        Args:
            session_id: 会话ID
            
        Returns:
            会话上下文，如果不存在则返回 None
        """
        if session_id in self.sessions:
            return self.sessions[session_id]
        # 从数据库恢复：重启后端后内存清空，但 DB 里仍有会话记录
        try:
            row = self.db.query(SessionModel).filter(SessionModel.id == session_id).first()
            if row is None:
                return None
            ctx = SessionContext(
                session_id=row.id,
                agent_id=row.agent_id,
                messages=[],
                metadata=getattr(row, "session_metadata", None) or {},
                created_at=row.created_at.timestamp() if hasattr(row.created_at, "timestamp") else float(row.created_at),
                last_active_at=row.last_active_at.timestamp() if hasattr(row.last_active_at, "timestamp") else time.time(),
            )
            self.sessions[session_id] = ctx
            return ctx
        except Exception as e:
            logger.warning("从数据库恢复会话失败", extra={"session_id": session_id, "error": str(e)})
            return None
    
    def create_session(self, agent_id: str) -> str:
        """
        创建新会话
        
        Args:
            agent_id: Agent ID
            
        Returns:
            新会话的ID
        """
        session_id = str(uuid.uuid4())
        session = self._create_session_context(session_id, agent_id)
        
        # 保存会话到数据库（字段名为 session_metadata）
        session_model = SessionModel(
            id=session_id,
            agent_id=agent_id,
            session_metadata=session.metadata
        )
        self.db.add(session_model)
        self.db.commit()
        
        logger.info(
            "创建新会话",
            extra={
                "session_id": session_id,
                "agent_id": agent_id
            }
        )
        
        return session_id
    
    def _create_session_context(self, session_id: str, agent_id: str) -> SessionContext:
        """
        创建会话上下文对象
        
        Args:
            session_id: 会话ID
            agent_id: Agent ID
            
        Returns:
            会话上下文
        """
        current_time = time.time()
        session = SessionContext(
            session_id=session_id,
            agent_id=agent_id,
            messages=[],
            metadata={},
            created_at=current_time,
            last_active_at=current_time
        )
        self.sessions[session_id] = session
        return session
    
    def cleanup_expired_sessions(self, timeout: Optional[int] = None):
        """
        清理过期会话
        
        Args:
            timeout: 超时时间（秒），默认使用配置的超时时间
        """
        if timeout is None:
            timeout = self.session_timeout
        
        current_time = time.time()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            if current_time - session.last_active_at > timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
            logger.info(
                "清理过期会话",
                extra={"session_id": session_id}
            )
        
        if expired_sessions:
            logger.info(
                f"清理了 {len(expired_sessions)} 个过期会话",
                extra={"timeout": timeout}
            )
    
    async def _save_message(
        self,
        session_id: str,
        role: str,
        content: str
    ):
        """
        保存消息到数据库
        
        Args:
            session_id: 会话ID
            role: 消息角色（user/assistant）
            content: 消息内容
        """
        try:
            message_model = MessageModel(
                id=str(uuid.uuid4()),
                session_id=session_id,
                role=role,
                content=content
            )
            self.db.add(message_model)
            self.db.commit()
            
            logger.debug(
                "消息已保存",
                extra={
                    "session_id": session_id,
                    "role": role,
                    "content_length": len(content)
                }
            )
        except Exception as e:
            logger.error(
                f"保存消息失败: {str(e)}",
                extra={"session_id": session_id, "role": role}
            )
            self.db.rollback()
    
    async def get_session_messages(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        获取会话的消息历史
        
        Args:
            session_id: 会话ID
            limit: 限制返回的消息数量
            
        Returns:
            消息列表
        """
        query = self.db.query(MessageModel).filter(
            MessageModel.session_id == session_id
        ).order_by(MessageModel.created_at)
        
        if limit:
            query = query.limit(limit)
        
        messages = query.all()
        
        return [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.timestamp()
            }
            for msg in messages
        ]
    
    async def delete_session(self, session_id: str) -> bool:
        """
        删除会话
        
        Args:
            session_id: 会话ID
            
        Returns:
            是否删除成功
        """
        # 从内存中删除
        if session_id in self.sessions:
            del self.sessions[session_id]
        
        # 从数据库中删除
        try:
            # 删除消息
            self.db.query(MessageModel).filter(
                MessageModel.session_id == session_id
            ).delete()
            
            # 删除会话
            session_model = self.db.query(SessionModel).filter(
                SessionModel.id == session_id
            ).first()
            
            if session_model:
                self.db.delete(session_model)
                self.db.commit()
                
                logger.info(
                    "会话已删除",
                    extra={"session_id": session_id}
                )
                return True
            else:
                logger.warning(
                    "会话不存在",
                    extra={"session_id": session_id}
                )
                return False
                
        except Exception as e:
            logger.error(
                f"删除会话失败: {str(e)}",
                extra={"session_id": session_id}
            )
            self.db.rollback()
            return False
