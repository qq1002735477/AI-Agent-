"""Unit tests for database models."""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import (
    Base,
    AgentModel,
    SessionModel,
    MessageModel,
    MemoryModel,
    PromptTemplateModel,
    WorkflowModel,
    WorkflowExecutionModel,
    ReflectionModel
)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_agent_model_creation(db_session):
    """Test creating an AgentModel."""
    agent = AgentModel(
        id="agent-001",
        name="Test Agent",
        description="A test agent",
        system_prompt="You are a helpful assistant",
        temperature=0.7,
        max_tokens=2000,
        model_name="gpt-3.5-turbo",
        tool_ids=["tool1", "tool2"],
        memory_type="buffer",
        memory_capacity=1000,
        enable_planning=True,
        enable_reflection=False
    )
    
    db_session.add(agent)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(AgentModel).filter_by(id="agent-001").first()
    assert retrieved is not None
    assert retrieved.name == "Test Agent"
    assert retrieved.temperature == 0.7
    assert retrieved.tool_ids == ["tool1", "tool2"]
    assert retrieved.enable_planning is True


def test_session_model_creation(db_session):
    """Test creating a SessionModel with relationship to AgentModel."""
    # Create agent first
    agent = AgentModel(
        id="agent-001",
        name="Test Agent",
        system_prompt="You are helpful"
    )
    db_session.add(agent)
    db_session.commit()
    
    # Create session
    session = SessionModel(
        id="session-001",
        agent_id="agent-001",
        user_id="user-001",
        session_metadata={"key": "value"},
        is_active=True
    )
    
    db_session.add(session)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(SessionModel).filter_by(id="session-001").first()
    assert retrieved is not None
    assert retrieved.agent_id == "agent-001"
    assert retrieved.user_id == "user-001"
    assert retrieved.is_active is True
    assert retrieved.agent.name == "Test Agent"


def test_message_model_creation(db_session):
    """Test creating a MessageModel."""
    # Create agent and session first
    agent = AgentModel(id="agent-001", name="Test Agent", system_prompt="Test")
    session = SessionModel(id="session-001", agent_id="agent-001")
    db_session.add(agent)
    db_session.add(session)
    db_session.commit()
    
    # Create message
    message = MessageModel(
        id="msg-001",
        session_id="session-001",
        role="user",
        content="Hello, world!",
        message_metadata={"source": "web"}
    )
    
    db_session.add(message)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(MessageModel).filter_by(id="msg-001").first()
    assert retrieved is not None
    assert retrieved.role == "user"
    assert retrieved.content == "Hello, world!"
    assert retrieved.session.id == "session-001"


def test_memory_model_creation(db_session):
    """Test creating a MemoryModel."""
    # Create agent and session first
    agent = AgentModel(id="agent-001", name="Test Agent", system_prompt="Test")
    session = SessionModel(id="session-001", agent_id="agent-001")
    db_session.add(agent)
    db_session.add(session)
    db_session.commit()
    
    # Create memory
    memory = MemoryModel(
        id="mem-001",
        session_id="session-001",
        user_id="user-001",
        content="User prefers concise answers",
        memory_type="episodic",
        importance=0.8,
        memory_metadata={"category": "preference"}
    )
    
    db_session.add(memory)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(MemoryModel).filter_by(id="mem-001").first()
    assert retrieved is not None
    assert retrieved.memory_type == "episodic"
    assert retrieved.importance == 0.8
    assert retrieved.content == "User prefers concise answers"


def test_prompt_template_model_creation(db_session):
    """Test creating a PromptTemplateModel."""
    template = PromptTemplateModel(
        id="tmpl-001",
        name="greeting_template",
        description="A greeting template",
        template="Hello {{name}}, welcome to {{place}}!",
        variables=["name", "place"],
        category="greetings",
        tags=["friendly", "welcome"]
    )
    
    db_session.add(template)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(PromptTemplateModel).filter_by(name="greeting_template").first()
    assert retrieved is not None
    assert retrieved.variables == ["name", "place"]
    assert retrieved.category == "greetings"
    assert "friendly" in retrieved.tags


def test_workflow_model_creation(db_session):
    """Test creating a WorkflowModel."""
    workflow = WorkflowModel(
        id="wf-001",
        name="Test Workflow",
        description="A test workflow",
        nodes=[
            {"id": "node1", "type": "agent"},
            {"id": "node2", "type": "tool"}
        ],
        start_node="node1",
        is_active=True,
        workflow_metadata={"version": "1.0"}
    )
    
    db_session.add(workflow)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(WorkflowModel).filter_by(id="wf-001").first()
    assert retrieved is not None
    assert retrieved.name == "Test Workflow"
    assert len(retrieved.nodes) == 2
    assert retrieved.start_node == "node1"


def test_workflow_execution_model_creation(db_session):
    """Test creating a WorkflowExecutionModel."""
    # Create workflow first
    workflow = WorkflowModel(
        id="wf-001",
        name="Test Workflow",
        nodes=[],
        start_node="node1"
    )
    db_session.add(workflow)
    db_session.commit()
    
    # Create execution
    execution = WorkflowExecutionModel(
        id="exec-001",
        workflow_id="wf-001",
        input_data="Test input",
        status="completed",
        node_outputs={"node1": "output1"},
        final_output="Final result"
    )
    
    db_session.add(execution)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(WorkflowExecutionModel).filter_by(id="exec-001").first()
    assert retrieved is not None
    assert retrieved.status == "completed"
    assert retrieved.workflow.name == "Test Workflow"


def test_reflection_model_creation(db_session):
    """Test creating a ReflectionModel."""
    reflection = ReflectionModel(
        id="ref-001",
        task="Complete user registration",
        execution_result={"status": "success", "time": 2.5},
        success_score=0.9,
        identified_issues=["Slow database query"],
        improvement_suggestions=["Add caching", "Optimize query"],
        effectiveness_score=0.7,
        applied_count=3
    )
    
    db_session.add(reflection)
    db_session.commit()
    
    # Query back
    retrieved = db_session.query(ReflectionModel).filter_by(id="ref-001").first()
    assert retrieved is not None
    assert retrieved.success_score == 0.9
    assert len(retrieved.improvement_suggestions) == 2
    assert retrieved.applied_count == 3


def test_cascade_delete_session(db_session):
    """Test that deleting a session cascades to messages and memories."""
    # Create agent, session, message, and memory
    agent = AgentModel(id="agent-001", name="Test Agent", system_prompt="Test")
    session = SessionModel(id="session-001", agent_id="agent-001")
    message = MessageModel(id="msg-001", session_id="session-001", role="user", content="Test")
    memory = MemoryModel(id="mem-001", session_id="session-001", content="Test", memory_type="short_term")
    
    db_session.add(agent)
    db_session.add(session)
    db_session.add(message)
    db_session.add(memory)
    db_session.commit()
    
    # Delete session
    db_session.delete(session)
    db_session.commit()
    
    # Verify messages and memories are also deleted
    assert db_session.query(MessageModel).filter_by(id="msg-001").first() is None
    assert db_session.query(MemoryModel).filter_by(id="mem-001").first() is None


def test_cascade_delete_agent(db_session):
    """Test that deleting an agent cascades to sessions."""
    # Create agent and session
    agent = AgentModel(id="agent-001", name="Test Agent", system_prompt="Test")
    session = SessionModel(id="session-001", agent_id="agent-001")
    
    db_session.add(agent)
    db_session.add(session)
    db_session.commit()
    
    # Delete agent
    db_session.delete(agent)
    db_session.commit()
    
    # Verify session is also deleted
    assert db_session.query(SessionModel).filter_by(id="session-001").first() is None
