"""Memory system API routes."""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from src.memory import MemorySystem, Memory
from src.database import get_db_manager

router = APIRouter(prefix="/api/sessions/{session_id}/memories", tags=["memories"])


class AddMemoryRequest(BaseModel):
    """Add memory request model."""
    content: str = Field(..., min_length=1, description="Memory content")
    memory_type: str = Field(..., description="Memory type: short_term, long_term, or episodic")
    importance: float = Field(default=0.5, ge=0.0, le=1.0, description="Importance score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class MemoryResponse(BaseModel):
    """Memory response model."""
    id: str
    content: str
    memory_type: str
    importance: float
    timestamp: float
    metadata: Dict[str, Any]


def get_memory_system() -> MemorySystem:
    """Get memory system dependency."""
    db_manager = get_db_manager()
    return MemorySystem(db_manager.get_session())


@router.get("", response_model=List[MemoryResponse])
async def get_memories(
    session_id: str,
    memory_type: Optional[str] = Query(None, description="Filter by memory type"),
    memory_system: MemorySystem = Depends(get_memory_system)
) -> List[MemoryResponse]:
    """
    Get memories for a session.
    
    Requirements: 5.6, 5.9
    
    Query parameters:
    - memory_type: Optional filter by memory type (short_term, long_term, episodic)
    """
    try:
        # Get memories
        memories = await memory_system.get_session_memories(
            session_id=session_id,
            memory_type=memory_type
        )
        
        return [
            MemoryResponse(
                id=memory.id,
                content=memory.content,
                memory_type=memory.memory_type,
                importance=memory.importance,
                timestamp=memory.timestamp,
                metadata=memory.metadata
            )
            for memory in memories
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get memories: {str(e)}")


@router.post("", response_model=MemoryResponse, status_code=201)
async def add_memory(
    session_id: str,
    request: AddMemoryRequest,
    memory_system: MemorySystem = Depends(get_memory_system)
) -> MemoryResponse:
    """
    Add a memory to a session.
    
    Requirements: 5.6, 5.9
    """
    try:
        # Validate memory type
        valid_types = ["short_term", "long_term", "episodic"]
        if request.memory_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid memory type. Must be one of: {', '.join(valid_types)}"
            )
        
        # Create memory
        import uuid
        from datetime import datetime
        
        memory = Memory(
            id=str(uuid.uuid4()),
            content=request.content,
            memory_type=request.memory_type,
            importance=request.importance,
            timestamp=datetime.now().timestamp(),
            metadata=request.metadata
        )
        
        # Add memory
        created_memory = await memory_system.add_memory(session_id, memory)
        
        return MemoryResponse(
            id=created_memory.id,
            content=created_memory.content,
            memory_type=created_memory.memory_type,
            importance=created_memory.importance,
            timestamp=created_memory.timestamp,
            metadata=created_memory.metadata
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add memory: {str(e)}")
