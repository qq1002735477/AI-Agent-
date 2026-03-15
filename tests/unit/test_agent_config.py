"""Unit tests for agent configuration module."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from src.agent.agent_config import AgentConfig, AgentConfigManager
from src.database.models import AgentModel, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database session for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def agent_config_manager(db_session):
    """Create an AgentConfigManager instance for testing."""
    return AgentConfigManager(db_session)


@pytest.fixture
def sample_agent_config():
    """Create a sample agent configuration for testing."""
    return AgentConfig(
        name="Test Agent",
        description="A test agent",
        system_prompt="You are a helpful assistant.",
        temperature=0.7,
        max_tokens=2000,
        model_name="gpt-3.5-turbo",
        tool_ids=["search", "calculator"],
        memory_type="buffer",
        memory_capacity=1000,
        enable_planning=False,
        enable_reflection=False
    )


class TestAgentConfig:
    """Test AgentConfig data class."""
    
    def test_agent_config_creation_with_defaults(self):
        """Test creating agent config with minimal required fields."""
        config = AgentConfig(
            name="Minimal Agent",
            system_prompt="You are helpful."
        )
        
        assert config.name == "Minimal Agent"
        assert config.system_prompt == "You are helpful."
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.model_name == "gpt-3.5-turbo"
        assert config.tool_ids == []
        assert config.memory_type == "buffer"
        assert config.memory_capacity == 1000
        assert config.enable_planning is False
        assert config.enable_reflection is False
        assert config.version == 1
        assert config.id is not None
        assert config.created_at > 0
        assert config.updated_at > 0
    
    def test_agent_config_creation_with_all_fields(self, sample_agent_config):
        """Test creating agent config with all fields specified."""
        config = sample_agent_config
        
        assert config.name == "Test Agent"
        assert config.description == "A test agent"
        assert config.system_prompt == "You are a helpful assistant."
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.model_name == "gpt-3.5-turbo"
        assert config.tool_ids == ["search", "calculator"]
        assert config.memory_type == "buffer"
        assert config.memory_capacity == 1000
        assert config.enable_planning is False
        assert config.enable_reflection is False
    
    def test_temperature_validation_valid_range(self):
        """Test temperature validation accepts valid values."""
        # Test lower bound
        config = AgentConfig(
            name="Test",
            system_prompt="Test",
            temperature=0.0
        )
        assert config.temperature == 0.0
        
        # Test upper bound
        config = AgentConfig(
            name="Test",
            system_prompt="Test",
            temperature=2.0
        )
        assert config.temperature == 2.0
        
        # Test middle value
        config = AgentConfig(
            name="Test",
            system_prompt="Test",
            temperature=1.0
        )
        assert config.temperature == 1.0
    
    def test_temperature_validation_below_range(self):
        """Test temperature validation rejects values below 0."""
        with pytest.raises(ValidationError) as exc_info:
            AgentConfig(
                name="Test",
                system_prompt="Test",
                temperature=-0.1
            )
        assert "temperature" in str(exc_info.value).lower()
    
    def test_temperature_validation_above_range(self):
        """Test temperature validation rejects values above 2."""
        with pytest.raises(ValidationError) as exc_info:
            AgentConfig(
                name="Test",
                system_prompt="Test",
                temperature=2.1
            )
        assert "temperature" in str(exc_info.value).lower()
    
    def test_max_tokens_validation_positive(self):
        """Test max_tokens validation accepts positive values."""
        config = AgentConfig(
            name="Test",
            system_prompt="Test",
            max_tokens=1000
        )
        assert config.max_tokens == 1000
    
    def test_max_tokens_validation_zero(self):
        """Test max_tokens validation rejects zero."""
        with pytest.raises(ValidationError) as exc_info:
            AgentConfig(
                name="Test",
                system_prompt="Test",
                max_tokens=0
            )
        assert "max_tokens" in str(exc_info.value).lower()
    
    def test_max_tokens_validation_negative(self):
        """Test max_tokens validation rejects negative values."""
        with pytest.raises(ValidationError) as exc_info:
            AgentConfig(
                name="Test",
                system_prompt="Test",
                max_tokens=-100
            )
        assert "max_tokens" in str(exc_info.value).lower()
    
    def test_memory_type_validation_valid(self):
        """Test memory_type validation accepts valid types."""
        for memory_type in ["buffer", "summary", "vector"]:
            config = AgentConfig(
                name="Test",
                system_prompt="Test",
                memory_type=memory_type
            )
            assert config.memory_type == memory_type
    
    def test_memory_type_validation_invalid(self):
        """Test memory_type validation rejects invalid types."""
        with pytest.raises(ValidationError) as exc_info:
            AgentConfig(
                name="Test",
                system_prompt="Test",
                memory_type="invalid_type"
            )
        assert "memory_type" in str(exc_info.value).lower()
    
    def test_name_required(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            AgentConfig(system_prompt="Test")
    
    def test_system_prompt_required(self):
        """Test that system_prompt is required."""
        with pytest.raises(ValidationError):
            AgentConfig(name="Test")
    
    def test_empty_name_rejected(self):
        """Test that empty name is rejected."""
        with pytest.raises(ValidationError):
            AgentConfig(name="", system_prompt="Test")
    
    def test_empty_system_prompt_rejected(self):
        """Test that empty system_prompt is rejected."""
        with pytest.raises(ValidationError):
            AgentConfig(name="Test", system_prompt="")


class TestAgentConfigManager:
    """Test AgentConfigManager class."""
    
    def test_create_agent(self, agent_config_manager, sample_agent_config):
        """Test creating a new agent."""
        created_config = agent_config_manager.create_agent(sample_agent_config)
        
        assert created_config.id == sample_agent_config.id
        assert created_config.name == sample_agent_config.name
        assert created_config.description == sample_agent_config.description
        assert created_config.system_prompt == sample_agent_config.system_prompt
        assert created_config.temperature == sample_agent_config.temperature
        assert created_config.max_tokens == sample_agent_config.max_tokens
        assert created_config.version == 1
    
    def test_create_agent_persists_to_database(self, agent_config_manager, sample_agent_config, db_session):
        """Test that created agent is persisted to database."""
        agent_config_manager.create_agent(sample_agent_config)
        
        # Query database directly
        agent_model = db_session.query(AgentModel).filter(
            AgentModel.id == sample_agent_config.id
        ).first()
        
        assert agent_model is not None
        assert agent_model.name == sample_agent_config.name
        assert agent_model.temperature == sample_agent_config.temperature
    
    def test_get_agent_existing(self, agent_config_manager, sample_agent_config):
        """Test getting an existing agent."""
        agent_config_manager.create_agent(sample_agent_config)
        
        retrieved_config = agent_config_manager.get_agent(sample_agent_config.id)
        
        assert retrieved_config is not None
        assert retrieved_config.id == sample_agent_config.id
        assert retrieved_config.name == sample_agent_config.name
        assert retrieved_config.system_prompt == sample_agent_config.system_prompt
    
    def test_get_agent_nonexistent(self, agent_config_manager):
        """Test getting a non-existent agent returns None."""
        retrieved_config = agent_config_manager.get_agent("nonexistent-id")
        assert retrieved_config is None
    
    def test_list_agents_empty(self, agent_config_manager):
        """Test listing agents when none exist."""
        agents = agent_config_manager.list_agents()
        assert agents == []
    
    def test_list_agents_multiple(self, agent_config_manager):
        """Test listing multiple agents."""
        # Create multiple agents
        config1 = AgentConfig(name="Agent 1", system_prompt="Prompt 1")
        config2 = AgentConfig(name="Agent 2", system_prompt="Prompt 2")
        config3 = AgentConfig(name="Agent 3", system_prompt="Prompt 3")
        
        agent_config_manager.create_agent(config1)
        agent_config_manager.create_agent(config2)
        agent_config_manager.create_agent(config3)
        
        agents = agent_config_manager.list_agents()
        
        assert len(agents) == 3
        agent_names = {agent.name for agent in agents}
        assert agent_names == {"Agent 1", "Agent 2", "Agent 3"}
    
    def test_update_agent_basic_fields(self, agent_config_manager, sample_agent_config):
        """Test updating basic agent fields."""
        agent_config_manager.create_agent(sample_agent_config)
        
        updates = {
            "name": "Updated Agent",
            "description": "Updated description",
            "temperature": 0.9
        }
        
        updated_config = agent_config_manager.update_agent(sample_agent_config.id, updates)
        
        assert updated_config.name == "Updated Agent"
        assert updated_config.description == "Updated description"
        assert updated_config.temperature == 0.9
        assert updated_config.version == 2  # Version incremented
    
    def test_update_agent_increments_version(self, agent_config_manager, sample_agent_config):
        """Test that updating agent increments version."""
        agent_config_manager.create_agent(sample_agent_config)
        
        # First update
        updated_config = agent_config_manager.update_agent(
            sample_agent_config.id,
            {"name": "Update 1"}
        )
        assert updated_config.version == 2
        
        # Second update
        updated_config = agent_config_manager.update_agent(
            sample_agent_config.id,
            {"name": "Update 2"}
        )
        assert updated_config.version == 3
        
        # Third update
        updated_config = agent_config_manager.update_agent(
            sample_agent_config.id,
            {"name": "Update 3"}
        )
        assert updated_config.version == 4
    
    def test_update_agent_updates_timestamp(self, agent_config_manager, sample_agent_config):
        """Test that updating agent updates the updated_at timestamp."""
        agent_config_manager.create_agent(sample_agent_config)
        original_updated_at = sample_agent_config.updated_at
        
        # Small delay to ensure timestamp difference
        import time
        time.sleep(0.01)
        
        updated_config = agent_config_manager.update_agent(
            sample_agent_config.id,
            {"name": "Updated"}
        )
        
        assert updated_config.updated_at > original_updated_at
    
    def test_update_agent_nonexistent(self, agent_config_manager):
        """Test updating a non-existent agent raises error."""
        with pytest.raises(ValueError) as exc_info:
            agent_config_manager.update_agent("nonexistent-id", {"name": "Test"})
        assert "not found" in str(exc_info.value).lower()
    
    def test_update_agent_validates_parameters(self, agent_config_manager, sample_agent_config):
        """Test that update validates parameters."""
        agent_config_manager.create_agent(sample_agent_config)
        
        # Try to update with invalid temperature
        with pytest.raises(ValidationError):
            agent_config_manager.update_agent(
                sample_agent_config.id,
                {"temperature": 3.0}  # Above valid range
            )
    
    def test_delete_agent_existing(self, agent_config_manager, sample_agent_config):
        """Test deleting an existing agent."""
        agent_config_manager.create_agent(sample_agent_config)
        
        result = agent_config_manager.delete_agent(sample_agent_config.id)
        
        assert result is True
        
        # Verify agent is deleted
        retrieved_config = agent_config_manager.get_agent(sample_agent_config.id)
        assert retrieved_config is None
    
    def test_delete_agent_nonexistent(self, agent_config_manager):
        """Test deleting a non-existent agent returns False."""
        result = agent_config_manager.delete_agent("nonexistent-id")
        assert result is False
    
    def test_agent_config_roundtrip(self, agent_config_manager, sample_agent_config):
        """Test that agent config can be saved and retrieved with same values."""
        # Create agent
        agent_config_manager.create_agent(sample_agent_config)
        
        # Retrieve agent
        retrieved_config = agent_config_manager.get_agent(sample_agent_config.id)
        
        # Verify all fields match
        assert retrieved_config.id == sample_agent_config.id
        assert retrieved_config.name == sample_agent_config.name
        assert retrieved_config.description == sample_agent_config.description
        assert retrieved_config.system_prompt == sample_agent_config.system_prompt
        assert retrieved_config.temperature == sample_agent_config.temperature
        assert retrieved_config.max_tokens == sample_agent_config.max_tokens
        assert retrieved_config.model_name == sample_agent_config.model_name
        assert retrieved_config.tool_ids == sample_agent_config.tool_ids
        assert retrieved_config.memory_type == sample_agent_config.memory_type
        assert retrieved_config.memory_capacity == sample_agent_config.memory_capacity
        assert retrieved_config.enable_planning == sample_agent_config.enable_planning
        assert retrieved_config.enable_reflection == sample_agent_config.enable_reflection
        assert retrieved_config.version == sample_agent_config.version
    
    def test_agent_with_empty_tool_ids(self, agent_config_manager):
        """Test creating agent with empty tool_ids list."""
        config = AgentConfig(
            name="No Tools Agent",
            system_prompt="Test",
            tool_ids=[]
        )
        
        agent_config_manager.create_agent(config)
        retrieved_config = agent_config_manager.get_agent(config.id)
        
        assert retrieved_config.tool_ids == []
    
    def test_agent_with_multiple_tool_ids(self, agent_config_manager):
        """Test creating agent with multiple tool IDs."""
        config = AgentConfig(
            name="Multi-Tool Agent",
            system_prompt="Test",
            tool_ids=["tool1", "tool2", "tool3", "tool4"]
        )
        
        agent_config_manager.create_agent(config)
        retrieved_config = agent_config_manager.get_agent(config.id)
        
        assert retrieved_config.tool_ids == ["tool1", "tool2", "tool3", "tool4"]
    
    def test_agent_with_planning_enabled(self, agent_config_manager):
        """Test creating agent with planning enabled."""
        config = AgentConfig(
            name="Planning Agent",
            system_prompt="Test",
            enable_planning=True
        )
        
        agent_config_manager.create_agent(config)
        retrieved_config = agent_config_manager.get_agent(config.id)
        
        assert retrieved_config.enable_planning is True
    
    def test_agent_with_reflection_enabled(self, agent_config_manager):
        """Test creating agent with reflection enabled."""
        config = AgentConfig(
            name="Reflection Agent",
            system_prompt="Test",
            enable_reflection=True
        )
        
        agent_config_manager.create_agent(config)
        retrieved_config = agent_config_manager.get_agent(config.id)
        
        assert retrieved_config.enable_reflection is True
    
    def test_update_preserves_unmodified_fields(self, agent_config_manager, sample_agent_config):
        """Test that update only changes specified fields."""
        agent_config_manager.create_agent(sample_agent_config)
        
        # Update only name
        updated_config = agent_config_manager.update_agent(
            sample_agent_config.id,
            {"name": "New Name"}
        )
        
        # Verify other fields unchanged
        assert updated_config.name == "New Name"
        assert updated_config.description == sample_agent_config.description
        assert updated_config.system_prompt == sample_agent_config.system_prompt
        assert updated_config.temperature == sample_agent_config.temperature
        assert updated_config.max_tokens == sample_agent_config.max_tokens
        assert updated_config.tool_ids == sample_agent_config.tool_ids
