"""Session management API routes."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from datetime import datetime

from src.conversation import ConversationEngine
from src.agent import AgentConfigManager
from src.database import get_db_manager
from src.memory import MemorySystem
from src.tools import ToolManager
from src.llm import LLMClient, LLMConfig
from src.config import get_config

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

# 全局对话引擎实例，避免每个请求创建新实例导致内存中的 sessions 丢失
_conversation_engine_instance: ConversationEngine | None = None


class CreateSessionRequest(BaseModel):
    """Create session request model."""
    agent_id: str = Field(..., description="Agent ID to use for this session")


class CreateSessionResponse(BaseModel):
    """Create session response model."""
    session_id: str
    agent_id: str
    created_at: float


class SendMessageRequest(BaseModel):
    """Send message request model."""
    message: str = Field(..., min_length=1, description="User message")


class MessageResponse(BaseModel):
    """Message response model."""
    id: str
    session_id: str
    role: str
    content: str
    timestamp: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SendMessageResponse(BaseModel):
    """Send message response model."""
    message_id: str
    response: str
    timestamp: float


def get_conversation_engine() -> ConversationEngine:
    """Get (or create) a singleton conversation engine.

    如果每次请求都新建 ConversationEngine，它内部维护的 sessions 字典会丢失，
    导致刚创建的 Session 在下一次请求中查不到，出现 `Session ... not found`。
    这里使用模块级单例，确保会话上下文常驻内存。
    """
    global _conversation_engine_instance
    if _conversation_engine_instance is None:
        db_manager = get_db_manager()
        config = get_config()

        # Initialize LLM client（将 dict 转为 LLMConfig）
        llm_dict = config.get_llm_config()
        llm_config = LLMConfig(**llm_dict)
        llm_client = LLMClient(llm_config)

        # Create a real SQLAlchemy Session
        db_session = db_manager.create_session()

        # Initialize memory system & tool manager
        memory_system = MemorySystem(db_session)
        tool_manager = ToolManager()

        _conversation_engine_instance = ConversationEngine(
            llm_client=llm_client,
            tool_manager=tool_manager,
            db_session=db_session,
            memory_system=memory_system,
        )

    return _conversation_engine_instance


def get_agent_manager() -> AgentConfigManager:
    """Get agent config manager dependency."""
    db_manager = get_db_manager()
    db_session = db_manager.create_session()
    return AgentConfigManager(db_session)


@router.post("", response_model=CreateSessionResponse, status_code=201)
async def create_session(
    request: CreateSessionRequest,
    engine: ConversationEngine = Depends(get_conversation_engine),
    agent_manager: AgentConfigManager = Depends(get_agent_manager)
) -> CreateSessionResponse:
    """
    Create a new conversation session.
    
    Requirements: 1.1, 1.3, 12.1, 12.3, 12.6, 13.4
    """
    try:
        # Verify agent exists（同步方法）
        agent = agent_manager.get_agent(request.agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail=f"Agent {request.agent_id} not found")
        
        # Create session
        session_id = engine.create_session(request.agent_id)
        session = engine.get_session(session_id)
        
        return CreateSessionResponse(
            session_id=session_id,
            agent_id=request.agent_id,
            created_at=session.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create session: {str(e)}")


@router.get("/{session_id}/messages", response_model=List[MessageResponse])
async def get_session_messages(
    session_id: str,
    engine: ConversationEngine = Depends(get_conversation_engine)
) -> List[MessageResponse]:
    """
    Get conversation message history for a session.
    
    Requirements: 1.1, 1.3, 12.1, 12.3, 12.6, 13.4
    """
    try:
        # Get session
        session = engine.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Get messages from database
        messages = await engine.get_session_messages(session_id)
        
        return [
            MessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp,
                metadata=msg.metadata
            )
            for msg in messages
        ]
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get messages: {str(e)}")


@router.post("/{session_id}/messages", response_model=SendMessageResponse)
async def send_message(
    session_id: str,
    request: SendMessageRequest,
    engine: ConversationEngine = Depends(get_conversation_engine),
    agent_manager: AgentConfigManager = Depends(get_agent_manager)
) -> SendMessageResponse:
    """
    Send a message to the agent (non-streaming).
    
    Requirements: 1.1, 1.3, 12.1, 12.3, 12.6, 13.4
    """
    try:
        # Get session
        session = engine.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Get agent config（同步方法）
        agent_config = agent_manager.get_agent(session.agent_id)
        if agent_config is None:
            raise HTTPException(status_code=404, detail=f"Agent {session.agent_id} not found")
        
        # Process message
        response = await engine.process_message(
            session_id=session_id,
            user_message=request.message,
            agent_config=agent_config
        )
        
        import uuid
        message_id = str(uuid.uuid4())
        
        return SendMessageResponse(
            message_id=message_id,
            response=response,
            timestamp=datetime.now().timestamp()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")


@router.post("/{session_id}/messages/stream")
async def send_message_stream(
    session_id: str,
    request: SendMessageRequest,
    engine: ConversationEngine = Depends(get_conversation_engine),
    agent_manager: AgentConfigManager = Depends(get_agent_manager)
):
    """
    Send a message to the agent with streaming response.
    
    Requirements: 1.1, 1.3, 12.1, 12.3, 12.6, 13.4
    """
    try:
        # Get session
        session = engine.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Get agent config（同步方法）
        agent_config = agent_manager.get_agent(session.agent_id)
        if agent_config is None:
            raise HTTPException(status_code=404, detail=f"Agent {session.agent_id} not found")
        
        # Stream response
        async def generate():
            try:
                async for chunk in engine.process_message_stream(
                    session_id=session_id,
                    user_message=request.message,
                    agent_config=agent_config
                ):
                    yield chunk
            except Exception as e:
                yield f"\n\nError: {str(e)}"
        
        return StreamingResponse(generate(), media_type="text/plain")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")


@router.delete("/{session_id}", status_code=204)
async def delete_session(
    session_id: str,
    engine: ConversationEngine = Depends(get_conversation_engine)
) -> None:
    """
    Delete a conversation session.
    
    Requirements: 1.1, 1.3, 12.1, 12.3, 12.6, 13.4
    """
    try:
        # Get session
        session = engine.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Delete session
        await engine.delete_session(session_id)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")
