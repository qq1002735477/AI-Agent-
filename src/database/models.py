"""SQLAlchemy database models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean, 
    DateTime, ForeignKey, Index, JSON
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

# Base class for all models
Base = declarative_base()


class AgentModel(Base):
    """Agent configuration model."""
    
    __tablename__ = "agents"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Basic info
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Configuration
    system_prompt = Column(Text, nullable=False)
    temperature = Column(Float, nullable=False, default=0.7)
    max_tokens = Column(Integer, nullable=False, default=2000)
    model_name = Column(String(100), nullable=False, default="gpt-3.5-turbo")
    
    # Tool and memory settings
    tool_ids = Column(JSON, nullable=False, default=list)  # List of tool IDs
    memory_type = Column(String(50), nullable=False, default="buffer")
    memory_capacity = Column(Integer, nullable=False, default=1000)
    
    # Advanced features
    enable_planning = Column(Boolean, nullable=False, default=False)
    enable_reflection = Column(Boolean, nullable=False, default=False)
    
    # Version control
    version = Column(Integer, nullable=False, default=1)
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sessions = relationship("SessionModel", back_populates="agent", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_agent_name", "name"),
        Index("idx_agent_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<AgentModel(id={self.id}, name={self.name})>"


class SessionModel(Base):
    """Conversation session model."""
    
    __tablename__ = "sessions"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Foreign key
    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    
    # Session info
    user_id = Column(String(36), nullable=True, index=True)
    session_metadata = Column(JSON, nullable=False, default=dict)
    
    # Status
    is_active = Column(Boolean, nullable=False, default=True)
    is_expired = Column(Boolean, nullable=False, default=False)
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_active_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expired_at = Column(DateTime, nullable=True)
    
    # Relationships
    agent = relationship("AgentModel", back_populates="sessions")
    messages = relationship("MessageModel", back_populates="session", cascade="all, delete-orphan")
    memories = relationship("MemoryModel", back_populates="session", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_session_agent_id", "agent_id"),
        Index("idx_session_user_id", "user_id"),
        Index("idx_session_created_at", "created_at"),
        Index("idx_session_last_active", "last_active_at"),
        Index("idx_session_active", "is_active"),
    )
    
    def __repr__(self):
        return f"<SessionModel(id={self.id}, agent_id={self.agent_id})>"


class MessageModel(Base):
    """Conversation message model."""
    
    __tablename__ = "messages"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Foreign key
    session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    
    # Message content
    role = Column(String(20), nullable=False)  # user, assistant, system, tool
    content = Column(Text, nullable=False)
    
    # Tool call info (for assistant messages)
    tool_calls = Column(JSON, nullable=True)
    
    # Tool response info (for tool messages)
    tool_call_id = Column(String(100), nullable=True)
    tool_name = Column(String(100), nullable=True)
    
    # Metadata
    message_metadata = Column(JSON, nullable=False, default=dict)
    token_count = Column(Integer, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    session = relationship("SessionModel", back_populates="messages")
    
    # Indexes
    __table_args__ = (
        Index("idx_message_session_id", "session_id"),
        Index("idx_message_created_at", "created_at"),
        Index("idx_message_role", "role"),
    )
    
    def __repr__(self):
        return f"<MessageModel(id={self.id}, role={self.role}, session_id={self.session_id})>"


class MemoryModel(Base):
    """Memory system model for storing agent memories."""
    
    __tablename__ = "memories"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Foreign key (optional - some memories may be global)
    session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=True)
    user_id = Column(String(36), nullable=True, index=True)
    
    # Memory content
    content = Column(Text, nullable=False)
    memory_type = Column(String(50), nullable=False)  # short_term, long_term, episodic, reflection
    
    # Memory attributes
    importance = Column(Float, nullable=False, default=0.5)
    embedding = Column(JSON, nullable=True)  # Store embedding vector for similarity search
    
    # Metadata
    memory_metadata = Column(JSON, nullable=False, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    accessed_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    access_count = Column(Integer, nullable=False, default=0)
    
    # Relationships
    session = relationship("SessionModel", back_populates="memories")
    
    # Indexes
    __table_args__ = (
        Index("idx_memory_session_id", "session_id"),
        Index("idx_memory_user_id", "user_id"),
        Index("idx_memory_type", "memory_type"),
        Index("idx_memory_importance", "importance"),
        Index("idx_memory_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<MemoryModel(id={self.id}, type={self.memory_type}, importance={self.importance})>"


class PromptTemplateModel(Base):
    """Prompt template model."""
    
    __tablename__ = "prompt_templates"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Template info
    name = Column(String(255), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    
    # Template content
    template = Column(Text, nullable=False)
    variables = Column(JSON, nullable=False, default=list)  # List of variable names
    
    # Metadata
    category = Column(String(100), nullable=True, index=True)
    tags = Column(JSON, nullable=False, default=list)
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index("idx_template_name", "name"),
        Index("idx_template_category", "category"),
    )
    
    def __repr__(self):
        return f"<PromptTemplateModel(id={self.id}, name={self.name})>"


class WorkflowModel(Base):
    """Workflow definition model."""
    
    __tablename__ = "workflows"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Workflow info
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Workflow definition
    nodes = Column(JSON, nullable=False)  # List of workflow nodes
    start_node = Column(String(100), nullable=False)
    
    # Status
    is_active = Column(Boolean, nullable=False, default=True)
    
    # Metadata
    workflow_metadata = Column(JSON, nullable=False, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    executions = relationship("WorkflowExecutionModel", back_populates="workflow", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_workflow_name", "name"),
        Index("idx_workflow_active", "is_active"),
        Index("idx_workflow_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<WorkflowModel(id={self.id}, name={self.name})>"


class WorkflowExecutionModel(Base):
    """Workflow execution history model."""
    
    __tablename__ = "workflow_executions"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Foreign key
    workflow_id = Column(String(36), ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False)
    
    # Execution info
    input_data = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="pending")  # pending, running, completed, failed
    
    # Execution results
    node_outputs = Column(JSON, nullable=False, default=dict)
    final_output = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    workflow = relationship("WorkflowModel", back_populates="executions")
    
    # Indexes
    __table_args__ = (
        Index("idx_execution_workflow_id", "workflow_id"),
        Index("idx_execution_status", "status"),
        Index("idx_execution_started_at", "started_at"),
    )
    
    def __repr__(self):
        return f"<WorkflowExecutionModel(id={self.id}, workflow_id={self.workflow_id}, status={self.status})>"


class ReflectionModel(Base):
    """Reflection record model for agent self-improvement."""
    
    __tablename__ = "reflections"
    
    # Primary key
    id = Column(String(36), primary_key=True)
    
    # Task info
    task = Column(Text, nullable=False)
    execution_result = Column(JSON, nullable=False)
    
    # Reflection analysis
    success_score = Column(Float, nullable=False)  # 0-1
    identified_issues = Column(JSON, nullable=False, default=list)
    improvement_suggestions = Column(JSON, nullable=False, default=list)
    
    # Effectiveness tracking
    effectiveness_score = Column(Float, nullable=False, default=0.0)
    applied_count = Column(Integer, nullable=False, default=0)
    
    # Metadata
    reflection_metadata = Column(JSON, nullable=False, default=dict)
    
    # Timestamp
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index("idx_reflection_success_score", "success_score"),
        Index("idx_reflection_effectiveness", "effectiveness_score"),
        Index("idx_reflection_created_at", "created_at"),
    )
    
    def __repr__(self):
        return f"<ReflectionModel(id={self.id}, success_score={self.success_score})>"
