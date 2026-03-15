"""Agent management API routes."""

from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime

from src.agent import AgentConfig, AgentConfigManager
from src.database import get_db_manager

router = APIRouter(prefix="/api/agents", tags=["agents"])


class AgentCreateRequest(BaseModel):
    """Agent creation request model."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    system_prompt: str = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, gt=0)
    model_name: str = Field(default="gpt-3.5-turbo")
    tool_ids: List[str] = Field(default_factory=list)
    memory_type: str = Field(default="buffer")
    memory_capacity: int = Field(default=1000, gt=0)
    enable_planning: bool = Field(default=False)
    enable_reflection: bool = Field(default=False)


class AgentUpdateRequest(BaseModel):
    """Agent update request model."""
    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = Field(None, max_length=500)
    system_prompt: str | None = Field(None, min_length=1)
    temperature: float | None = Field(None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(None, gt=0)
    model_name: str | None = None
    tool_ids: List[str] | None = None
    memory_type: str | None = None
    memory_capacity: int | None = Field(None, gt=0)
    enable_planning: bool | None = None
    enable_reflection: bool | None = None


class AgentResponse(BaseModel):
    """Agent response model."""
    id: str
    name: str
    description: str
    system_prompt: str
    temperature: float
    max_tokens: int
    model_name: str
    tool_ids: List[str]
    memory_type: str
    memory_capacity: int
    enable_planning: bool
    enable_reflection: bool
    version: int
    created_at: float
    updated_at: float


def get_agent_manager() -> AgentConfigManager:
    """Get agent config manager dependency.

    注意：DatabaseManager.get_session 返回的是 contextmanager，这里需要真正的 Session
    实例，因此使用 create_session()。
    """
    db_manager = get_db_manager()
    db_session = db_manager.create_session()
    return AgentConfigManager(db_session)


@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(
    request: AgentCreateRequest,
    manager: AgentConfigManager = Depends(get_agent_manager)
) -> AgentResponse:
    """
    Create a new Agent.
    
    Requirements: 2.1, 2.2, 2.5
    """
    try:
        # Create agent config
        import uuid
        agent_id = str(uuid.uuid4())
        now = datetime.now().timestamp()
        
        config = AgentConfig(
            id=agent_id,
            name=request.name,
            description=request.description,
            system_prompt=request.system_prompt,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            model_name=request.model_name,
            tool_ids=request.tool_ids,
            memory_type=request.memory_type,
            memory_capacity=request.memory_capacity,
            enable_planning=request.enable_planning,
            enable_reflection=request.enable_reflection,
            version=1,
            created_at=now,
            updated_at=now
        )
        
        # Save agent（同步方法，无需 await）
        created_agent = manager.create_agent(config)
        return AgentResponse(**created_agent.model_dump())
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create agent: {str(e)}")


@router.get("", response_model=List[AgentResponse])
async def list_agents(
    manager: AgentConfigManager = Depends(get_agent_manager)
) -> List[AgentResponse]:
    """
    List all Agents.
    
    Requirements: 2.1, 2.2, 2.5
    """
    try:
        agents = manager.list_agents()
        return [AgentResponse(**agent.model_dump()) for agent in agents]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list agents: {str(e)}")


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    manager: AgentConfigManager = Depends(get_agent_manager)
) -> AgentResponse:
    """
    Get Agent details.
    
    Requirements: 2.1, 2.2, 2.5
    """
    try:
        agent = manager.get_agent(agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
        
        return AgentResponse(**agent.model_dump())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get agent: {str(e)}")


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    request: AgentUpdateRequest,
    manager: AgentConfigManager = Depends(get_agent_manager)
) -> AgentResponse:
    """
    Update Agent configuration.
    
    Requirements: 2.1, 2.2, 2.5
    """
    try:
        # Get existing agent（同步方法）
        existing_agent = manager.get_agent(agent_id)
        if existing_agent is None:
            raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
        
        # Build updates dict
        updates = {}
        for field, value in request.model_dump(exclude_unset=True).items():
            if value is not None:
                updates[field] = value
        
        if not updates:
            return AgentResponse(**existing_agent.model_dump())
        
        # Update agent（同步方法）
        updated_agent = manager.update_agent(agent_id, updates)
        
        return AgentResponse(**updated_agent.model_dump())
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update agent: {str(e)}")


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: str,
    manager: AgentConfigManager = Depends(get_agent_manager)
) -> None:
    """
    Delete Agent.
    
    Requirements: 2.1, 2.2, 2.5
    """
    try:
        # Check if agent exists（同步方法）
        agent = manager.get_agent(agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")
        
        # Delete agent（同步方法）
        manager.delete_agent(agent_id)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete agent: {str(e)}")
