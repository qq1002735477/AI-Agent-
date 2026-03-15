"""WebSocket API routes."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from typing import Dict
import json

from src.conversation import ConversationEngine
from src.agent import AgentConfigManager
from src.database import get_db_manager
from src.memory import MemorySystem
from src.tools import ToolManager
from src.llm import LLMClient, LLMConfig
from src.config import get_config
from src.utils import StructuredLogger

router = APIRouter(tags=["websocket"])
logger = StructuredLogger("WebSocket")


def get_conversation_engine() -> ConversationEngine:
    """Get conversation engine instance."""
    db_manager = get_db_manager()
    config = get_config()
    
    # Initialize LLM client
    llm_dict = config.get_llm_config()
    llm_config = LLMConfig(**llm_dict)
    llm_client = LLMClient(llm_config)
    
    # Initialize memory system
    memory_system = MemorySystem(db_manager.create_session())
    
    # Initialize tool manager
    tool_manager = ToolManager()
    
    return ConversationEngine(
        llm_client=llm_client,
        memory_system=memory_system,
        tool_manager=tool_manager
    )


def get_agent_manager() -> AgentConfigManager:
    """Get agent config manager instance."""
    db_manager = get_db_manager()
    return AgentConfigManager(db_manager.create_session())


@router.websocket("/ws/chat/{session_id}")
async def websocket_chat(websocket: WebSocket, session_id: str):
    """
    WebSocket chat interface for real-time conversation.
    
    Requirements: 1.3, 13.4, 14.3
    
    Message format:
    - Client sends: {"message": "user message text"}
    - Server sends: streaming text chunks
    - Server sends on error: {"error": "error message"}
    """
    await websocket.accept()
    logger.info(f"WebSocket connection established for session {session_id}")
    
    engine = None
    agent_manager = None
    
    try:
        # Initialize dependencies
        engine = get_conversation_engine()
        agent_manager = get_agent_manager()
        
        # Verify session exists
        session = engine.get_session(session_id)
        if session is None:
            await websocket.send_json({"error": f"Session {session_id} not found"})
            await websocket.close(code=1008, reason="Session not found")
            return
        
        # Get agent config（同步方法）
        agent_config = agent_manager.get_agent(session.agent_id)
        if agent_config is None:
            await websocket.send_json({"error": f"Agent {session.agent_id} not found"})
            await websocket.close(code=1008, reason="Agent not found")
            return
        
        logger.info(f"WebSocket ready for session {session_id} with agent {session.agent_id}")
        
        # Main message loop
        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                
                # Parse message
                try:
                    message_data = json.loads(data)
                    user_message = message_data.get("message", "")
                except json.JSONDecodeError:
                    # Treat as plain text message
                    user_message = data
                
                if not user_message or not user_message.strip():
                    await websocket.send_json({"error": "Empty message"})
                    continue
                
                logger.info(f"Received message in session {session_id}: {user_message[:50]}...")
                
                # Process message and stream response
                try:
                    async for chunk in engine.process_message_stream(
                        session_id=session_id,
                        user_message=user_message,
                        agent_config=agent_config
                    ):
                        await websocket.send_text(chunk)
                    
                    # Send end-of-stream marker
                    await websocket.send_json({"done": True})
                    
                except Exception as e:
                    logger.error(f"Error processing message: {str(e)}", error=e)
                    await websocket.send_json({"error": f"Failed to process message: {str(e)}"})
            
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for session {session_id}")
                break
            
            except Exception as e:
                logger.error(f"Error in message loop: {str(e)}", error=e)
                await websocket.send_json({"error": f"Internal error: {str(e)}"})
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected during initialization for session {session_id}")
    
    except Exception as e:
        logger.error(f"Fatal error in WebSocket handler: {str(e)}", error=e)
        try:
            await websocket.send_json({"error": f"Fatal error: {str(e)}"})
            await websocket.close(code=1011, reason="Internal server error")
        except:
            pass
    
    finally:
        logger.info(f"WebSocket connection closed for session {session_id}")
