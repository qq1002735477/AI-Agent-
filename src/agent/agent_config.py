"""Agent configuration management module."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from ..database.models import AgentModel
from ..utils import StructuredLogger

logger = StructuredLogger("AgentConfig")


class AgentConfig(BaseModel):
    """
    Agent configuration data class using Pydantic.
    
    Defines all configuration parameters for an AI Agent including
    LLM settings, tool associations, memory configuration, and advanced features.
    """
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(default="")
    system_prompt: str = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, gt=0)
    model_name: str = Field(default="gpt-3.5-turbo")
    tool_ids: List[str] = Field(default_factory=list)
    memory_type: str = Field(default="buffer")
    memory_capacity: int = Field(default=1000, gt=0)
    enable_planning: bool = Field(default=False)
    enable_reflection: bool = Field(default=False)
    version: int = Field(default=1, ge=1)
    created_at: float = Field(default_factory=lambda: datetime.utcnow().timestamp())
    updated_at: float = Field(default_factory=lambda: datetime.utcnow().timestamp())
    
    @field_validator("memory_type")
    @classmethod
    def validate_memory_type(cls, v: str) -> str:
        """Validate memory type is one of the allowed values."""
        allowed_types = ["buffer", "summary", "vector"]
        if v not in allowed_types:
            raise ValueError(f"memory_type must be one of {allowed_types}, got '{v}'")
        return v
    
    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        """Validate temperature is within valid range."""
        if not 0.0 <= v <= 2.0:
            raise ValueError(f"temperature must be between 0.0 and 2.0, got {v}")
        return v
    
    @field_validator("max_tokens")
    @classmethod
    def validate_max_tokens(cls, v: int) -> int:
        """Validate max_tokens is positive."""
        if v <= 0:
            raise ValueError(f"max_tokens must be positive, got {v}")
        return v
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "name": "Customer Support Agent",
                "description": "An agent for handling customer support queries",
                "system_prompt": "You are a helpful customer support assistant.",
                "temperature": 0.7,
                "max_tokens": 2000,
                "model_name": "gpt-3.5-turbo",
                "tool_ids": ["search", "calculator"],
                "memory_type": "buffer",
                "memory_capacity": 1000,
                "enable_planning": False,
                "enable_reflection": False
            }
        }


class AgentConfigManager:
    """
    Agent configuration manager.
    
    Manages CRUD operations for agent configurations with:
    - Configuration parameter validation
    - Version management (increments on updates)
    - Persistence to database using AgentModel
    """
    
    def __init__(self, db_session: Session):
        """
        Initialize agent configuration manager.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session
    
    def create_agent(self, config: AgentConfig) -> AgentConfig:
        """
        Create a new agent with the given configuration.
        
        Args:
            config: Agent configuration
            
        Returns:
            Created agent configuration
            
        Raises:
            ValueError: If configuration validation fails
        """
        # Validate configuration (Pydantic already validates, but we log it)
        logger.info(
            "Creating new agent",
            agent_id=config.id,
            agent_name=config.name
        )
        
        # Create database model
        agent_model = AgentModel(
            id=config.id,
            name=config.name,
            description=config.description,
            system_prompt=config.system_prompt,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            model_name=config.model_name,
            tool_ids=config.tool_ids,
            memory_type=config.memory_type,
            memory_capacity=config.memory_capacity,
            enable_planning=config.enable_planning,
            enable_reflection=config.enable_reflection,
            version=config.version,
            created_at=datetime.fromtimestamp(config.created_at),
            updated_at=datetime.fromtimestamp(config.updated_at)
        )
        
        # Save to database
        self.db.add(agent_model)
        self.db.commit()
        self.db.refresh(agent_model)
        
        logger.info(
            "Agent created successfully",
            agent_id=config.id,
            agent_name=config.name,
            version=config.version
        )
        
        return config
    
    def update_agent(self, agent_id: str, updates: Dict[str, Any]) -> AgentConfig:
        """
        Update an existing agent configuration.
        
        Saves configuration history by incrementing the version number.
        
        Args:
            agent_id: Agent ID to update
            updates: Dictionary of fields to update
            
        Returns:
            Updated agent configuration
            
        Raises:
            ValueError: If agent not found or validation fails
        """
        # Get existing agent
        agent_model = self.db.query(AgentModel).filter(AgentModel.id == agent_id).first()
        if not agent_model:
            raise ValueError(f"Agent not found: {agent_id}")
        
        logger.info(
            "Updating agent",
            agent_id=agent_id,
            current_version=agent_model.version,
            updates=list(updates.keys())
        )
        
        # Convert model to config for validation
        current_config = self._model_to_config(agent_model)
        
        # Apply updates to config
        config_dict = current_config.model_dump()
        config_dict.update(updates)
        
        # Increment version
        config_dict["version"] = agent_model.version + 1
        config_dict["updated_at"] = datetime.utcnow().timestamp()
        
        # Validate updated configuration
        updated_config = AgentConfig(**config_dict)
        
        # Update database model
        for key, value in updates.items():
            if hasattr(agent_model, key):
                setattr(agent_model, key, value)
        
        agent_model.version = updated_config.version
        agent_model.updated_at = datetime.fromtimestamp(updated_config.updated_at)
        
        self.db.commit()
        self.db.refresh(agent_model)
        
        logger.info(
            "Agent updated successfully",
            agent_id=agent_id,
            new_version=agent_model.version
        )
        
        return updated_config
    
    def get_agent(self, agent_id: str) -> Optional[AgentConfig]:
        """
        Get agent configuration by ID.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Agent configuration or None if not found
        """
        agent_model = self.db.query(AgentModel).filter(AgentModel.id == agent_id).first()
        if not agent_model:
            logger.warning("Agent not found", agent_id=agent_id)
            return None
        
        return self._model_to_config(agent_model)
    
    def list_agents(self) -> List[AgentConfig]:
        """
        List all agent configurations.
        
        Returns:
            List of agent configurations
        """
        agent_models = self.db.query(AgentModel).all()
        return [self._model_to_config(model) for model in agent_models]
    
    def delete_agent(self, agent_id: str) -> bool:
        """
        Delete an agent configuration.
        
        Args:
            agent_id: Agent ID to delete
            
        Returns:
            True if deleted, False if not found
        """
        agent_model = self.db.query(AgentModel).filter(AgentModel.id == agent_id).first()
        if not agent_model:
            logger.warning("Agent not found for deletion", agent_id=agent_id)
            return False
        
        logger.info("Deleting agent", agent_id=agent_id, agent_name=agent_model.name)
        
        self.db.delete(agent_model)
        self.db.commit()
        
        logger.info("Agent deleted successfully", agent_id=agent_id)
        return True
    
    def _model_to_config(self, model: AgentModel) -> AgentConfig:
        """
        Convert database model to configuration object.
        
        Args:
            model: AgentModel instance
            
        Returns:
            AgentConfig instance
        """
        return AgentConfig(
            id=model.id,
            name=model.name,
            description=model.description or "",
            system_prompt=model.system_prompt,
            temperature=model.temperature,
            max_tokens=model.max_tokens,
            model_name=model.model_name,
            tool_ids=model.tool_ids or [],
            memory_type=model.memory_type,
            memory_capacity=model.memory_capacity,
            enable_planning=model.enable_planning,
            enable_reflection=model.enable_reflection,
            version=model.version,
            created_at=model.created_at.timestamp(),
            updated_at=model.updated_at.timestamp()
        )
