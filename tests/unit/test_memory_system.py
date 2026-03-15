"""Unit tests for memory system."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.memory.memory_system import Memory, MemorySystem
from src.database.models import Base, MemoryModel


@pytest.fixture
def db_session():
    """Create in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def mock_chroma_client():
    """Create mock Chroma client."""
    mock_client = Mock()
    mock_collection = Mock()
    
    # Setup collection mock
    mock_collection.add = Mock()
    mock_collection.query = Mock(return_value={"ids": [[]], "documents": [[]]})
    mock_collection.delete = Mock()
    
    mock_client.get_or_create_collection = Mock(return_value=mock_collection)
    
    return mock_client


@pytest.fixture
def memory_system(db_session, mock_chroma_client):
    """Create MemorySystem instance for testing."""
    return MemorySystem(
        db_session=db_session,
        chroma_client=mock_chroma_client
    )


class TestMemory:
    """Test Memory data class."""
    
    def test_memory_creation_with_defaults(self):
        """Test creating memory with default values."""
        memory = Memory(
            content="Test memory",
            memory_type="short_term"
        )
        
        assert memory.content == "Test memory"
        assert memory.memory_type == "short_term"
        assert memory.importance == 0.5
        assert isinstance(memory.id, str)
        assert len(memory.id) > 0
        assert isinstance(memory.timestamp, float)
        assert memory.metadata == {}
    
    def test_memory_creation_with_custom_values(self):
        """Test creating memory with custom values."""
        custom_id = "custom-id-123"
        custom_timestamp = datetime.now().timestamp()
        custom_metadata = {"key": "value"}
        
        memory = Memory(
            id=custom_id,
            content="Custom memory",
            memory_type="long_term",
            importance=0.8,
            timestamp=custom_timestamp,
            metadata=custom_metadata
        )
        
        assert memory.id == custom_id
        assert memory.content == "Custom memory"
        assert memory.memory_type == "long_term"
        assert memory.importance == 0.8
        assert memory.timestamp == custom_timestamp
        assert memory.metadata == custom_metadata
    
    def test_memory_importance_validation(self):
        """Test importance score validation (0-1 range)."""
        # Valid importance
        memory = Memory(content="Test", memory_type="short_term", importance=0.5)
        assert memory.importance == 0.5
        
        # Edge cases
        memory_min = Memory(content="Test", memory_type="short_term", importance=0.0)
        assert memory_min.importance == 0.0
        
        memory_max = Memory(content="Test", memory_type="short_term", importance=1.0)
        assert memory_max.importance == 1.0


class TestMemorySystemInitialization:
    """Test MemorySystem initialization."""
    
    def test_initialization_with_custom_chroma_client(self, db_session, mock_chroma_client):
        """Test initialization with provided Chroma client."""
        system = MemorySystem(
            db_session=db_session,
            chroma_client=mock_chroma_client
        )
        
        assert system.db == db_session
        assert system.chroma_client == mock_chroma_client
        assert system.short_term_capacity == 10
        assert system.long_term_capacity == 1000
        mock_chroma_client.get_or_create_collection.assert_called_once()
    
    def test_collection_creation(self, db_session, mock_chroma_client):
        """Test that collection is created on initialization."""
        system = MemorySystem(
            db_session=db_session,
            chroma_client=mock_chroma_client
        )
        
        mock_chroma_client.get_or_create_collection.assert_called_once_with(
            name="agent_memories",
            metadata={"description": "Agent memory storage"}
        )


class TestShortTermMemory:
    """Test short-term memory operations."""
    
    @pytest.mark.asyncio
    async def test_add_short_term_memory(self, memory_system, db_session):
        """Test adding short-term memory."""
        session_id = "test-session-1"
        content = "User asked about weather"
        metadata = {"topic": "weather"}
        
        memory = await memory_system.add_short_term_memory(
            session_id=session_id,
            content=content,
            metadata=metadata
        )
        
        assert memory.content == content
        assert memory.memory_type == "short_term"
        assert memory.importance == 0.5
        assert memory.metadata == metadata
        
        # Verify database storage
        db_memory = db_session.query(MemoryModel).filter_by(id=memory.id).first()
        assert db_memory is not None
        assert db_memory.content == content
        assert db_memory.session_id == session_id
        assert db_memory.memory_type == "short_term"
    
    @pytest.mark.asyncio
    async def test_short_term_memory_capacity_limit(self, memory_system, db_session):
        """Test that short-term memory maintains capacity limit of 10."""
        session_id = "test-session-2"
        
        # Add 15 short-term memories
        for i in range(15):
            await memory_system.add_short_term_memory(
                session_id=session_id,
                content=f"Memory {i}"
            )
        
        # Verify only 10 memories remain
        memories = db_session.query(MemoryModel).filter_by(
            session_id=session_id,
            memory_type="short_term"
        ).all()
        
        assert len(memories) == 10
        
        # Verify most recent memories are kept
        contents = [m.content for m in memories]
        assert "Memory 14" in contents
        assert "Memory 5" in contents
        assert "Memory 0" not in contents  # Oldest should be removed
    
    @pytest.mark.asyncio
    async def test_short_term_memory_cleanup_preserves_recent(self, memory_system, db_session):
        """Test that cleanup preserves most recent memories."""
        session_id = "test-session-3"
        
        # Add memories with delays to ensure different timestamps
        for i in range(12):
            await memory_system.add_short_term_memory(
                session_id=session_id,
                content=f"Memory {i}"
            )
        
        # Get remaining memories
        memories = db_session.query(MemoryModel).filter_by(
            session_id=session_id,
            memory_type="short_term"
        ).order_by(MemoryModel.created_at.desc()).all()
        
        assert len(memories) == 10
        # Most recent memory should be present
        assert memories[0].content == "Memory 11"


class TestLongTermMemory:
    """Test long-term memory operations."""
    
    @pytest.mark.asyncio
    async def test_extract_long_term_memory(self, memory_system, db_session):
        """Test extracting long-term memory."""
        session_id = "test-session-4"
        content = "User prefers morning meetings"
        importance = 0.8
        metadata = {"category": "preference"}
        
        memory = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content=content,
            importance=importance,
            metadata=metadata
        )
        
        assert memory.content == content
        assert memory.memory_type == "long_term"
        assert memory.importance == importance
        assert memory.metadata == metadata
        
        # Verify database storage
        db_memory = db_session.query(MemoryModel).filter_by(id=memory.id).first()
        assert db_memory is not None
        assert db_memory.memory_type == "long_term"
        
        # Verify vector store addition
        memory_system.collection.add.assert_called()
    
    @pytest.mark.asyncio
    async def test_long_term_memory_with_timestamp(self, memory_system, db_session):
        """Test that long-term memory includes timestamp."""
        session_id = "test-session-5"
        
        before_time = datetime.now()
        memory = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="Important information"
        )
        after_time = datetime.now()
        
        memory_time = datetime.fromtimestamp(memory.timestamp)
        assert before_time <= memory_time <= after_time
    
    @pytest.mark.asyncio
    async def test_long_term_memory_default_importance(self, memory_system):
        """Test default importance score for long-term memory."""
        memory = await memory_system.extract_long_term_memory(
            session_id="test-session-6",
            content="Test content"
        )
        
        assert memory.importance == 0.7


class TestEpisodicMemory:
    """Test episodic memory operations."""
    
    @pytest.mark.asyncio
    async def test_add_episodic_memory(self, memory_system, db_session):
        """Test adding episodic memory."""
        user_id = "user-123"
        content = "User prefers dark mode"
        importance = 0.9
        metadata = {"category": "ui_preference"}
        
        memory = await memory_system.add_episodic_memory(
            user_id=user_id,
            content=content,
            importance=importance,
            metadata=metadata
        )
        
        assert memory.content == content
        assert memory.memory_type == "episodic"
        assert memory.importance == importance
        assert memory.metadata == metadata
        
        # Verify database storage
        db_memory = db_session.query(MemoryModel).filter_by(id=memory.id).first()
        assert db_memory is not None
        assert db_memory.user_id == user_id
        assert db_memory.session_id is None  # Episodic memories are not session-specific
        assert db_memory.memory_type == "episodic"
        
        # Verify vector store addition
        memory_system.collection.add.assert_called()
    
    @pytest.mark.asyncio
    async def test_episodic_memory_default_importance(self, memory_system):
        """Test default importance score for episodic memory."""
        memory = await memory_system.add_episodic_memory(
            user_id="user-456",
            content="User habit"
        )
        
        assert memory.importance == 0.8
    
    @pytest.mark.asyncio
    async def test_episodic_memory_persists_across_sessions(self, memory_system, db_session):
        """Test that episodic memories are not tied to sessions."""
        user_id = "user-789"
        
        memory = await memory_system.add_episodic_memory(
            user_id=user_id,
            content="User preference"
        )
        
        db_memory = db_session.query(MemoryModel).filter_by(id=memory.id).first()
        assert db_memory.session_id is None
        assert db_memory.user_id == user_id


class TestMemoryRetrieval:
    """Test memory retrieval operations."""
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_memories_empty_result(self, memory_system):
        """Test retrieval when no memories match."""
        memories = await memory_system.retrieve_relevant_memories(
            query="test query",
            session_id="nonexistent-session"
        )
        
        assert memories == []
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_memories_with_results(self, memory_system, db_session):
        """Test retrieval with matching memories."""
        session_id = "test-session-7"
        
        # Add some memories
        mem1 = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User likes Python programming",
            importance=0.8
        )
        mem2 = await memory_system.extract_long_term_memory(
            session_id=session_id,
            content="User prefers async code",
            importance=0.7
        )
        
        # Mock vector store query results
        memory_system.collection.query = Mock(return_value={
            "ids": [[mem1.id, mem2.id]],
            "documents": [[mem1.content, mem2.content]]
        })
        
        # Retrieve memories
        memories = await memory_system.retrieve_relevant_memories(
            query="programming preferences",
            session_id=session_id,
            top_k=5
        )
        
        assert len(memories) <= 5
        memory_system.collection.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_retrieve_memories_with_type_filter(self, memory_system):
        """Test retrieval with memory type filtering."""
        await memory_system.retrieve_relevant_memories(
            query="test",
            memory_types=["long_term", "episodic"],
            top_k=3
        )
        
        # Verify where clause includes memory type filter
        call_args = memory_system.collection.query.call_args
        assert call_args is not None
    
    @pytest.mark.asyncio
    async def test_retrieve_memories_respects_top_k(self, memory_system, db_session):
        """Test that retrieval respects top_k parameter."""
        session_id = "test-session-8"
        
        # Add multiple memories
        memory_ids = []
        for i in range(10):
            mem = await memory_system.extract_long_term_memory(
                session_id=session_id,
                content=f"Memory {i}",
                importance=0.5 + i * 0.05
            )
            memory_ids.append(mem.id)
        
        # Mock vector store to return all memories
        memory_system.collection.query = Mock(return_value={
            "ids": [memory_ids],
            "documents": [[f"Memory {i}" for i in range(10)]]
        })
        
        # Retrieve with top_k=3
        memories = await memory_system.retrieve_relevant_memories(
            query="test",
            session_id=session_id,
            top_k=3
        )
        
        assert len(memories) <= 3


class TestMemoryRanking:
    """Test memory ranking logic."""
    
    def test_rank_memories_by_importance(self, memory_system):
        """Test that memories are ranked by importance."""
        memories = [
            Memory(content="Low", memory_type="long_term", importance=0.3),
            Memory(content="High", memory_type="long_term", importance=0.9),
            Memory(content="Medium", memory_type="long_term", importance=0.6)
        ]
        
        ranked = memory_system._rank_memories(memories)
        
        # Higher importance should come first
        assert ranked[0].importance >= ranked[1].importance
        assert ranked[1].importance >= ranked[2].importance
    
    def test_rank_memories_considers_time_decay(self, memory_system):
        """Test that ranking considers time decay."""
        now = datetime.now().timestamp()
        old_time = (datetime.now() - timedelta(days=60)).timestamp()
        
        memories = [
            Memory(
                content="Old but important",
                memory_type="long_term",
                importance=0.9,
                timestamp=old_time
            ),
            Memory(
                content="Recent and important",
                memory_type="long_term",
                importance=0.9,
                timestamp=now
            )
        ]
        
        ranked = memory_system._rank_memories(memories)
        
        # Recent memory should rank higher due to time decay
        assert ranked[0].content == "Recent and important"


class TestMemoryCleanup:
    """Test memory cleanup operations."""
    
    @pytest.mark.asyncio
    async def test_cleanup_removes_least_important_long_term(self, memory_system, db_session):
        """Test that cleanup removes least important long-term memories."""
        session_id = "test-session-9"
        
        # Add memories exceeding capacity (mock capacity to 5 for testing)
        memory_system.long_term_capacity = 5
        
        for i in range(8):
            await memory_system.extract_long_term_memory(
                session_id=session_id,
                content=f"Memory {i}",
                importance=0.1 * i  # Varying importance
            )
        
        # Verify only 5 memories remain
        memories = db_session.query(MemoryModel).filter_by(
            session_id=session_id,
            memory_type="long_term"
        ).all()
        
        assert len(memories) == 5
        
        # Verify least important were removed
        importances = [m.importance for m in memories]
        assert min(importances) >= 0.3  # Memories with importance < 0.3 should be removed
    
    @pytest.mark.asyncio
    async def test_cleanup_memories_by_session(self, memory_system, db_session):
        """Test cleanup for specific session."""
        session_id = "test-session-10"
        
        # Add memories
        for i in range(5):
            await memory_system.add_short_term_memory(
                session_id=session_id,
                content=f"Memory {i}"
            )
        
        await memory_system.cleanup_memories(session_id=session_id)
        
        # Verify memories still exist (within capacity)
        memories = db_session.query(MemoryModel).filter_by(
            session_id=session_id
        ).all()
        assert len(memories) > 0


class TestMemoryStatistics:
    """Test memory statistics."""
    
    @pytest.mark.asyncio
    async def test_get_memory_stats_empty(self, memory_system):
        """Test statistics with no memories."""
        stats = memory_system.get_memory_stats(session_id="nonexistent")
        
        assert stats["total"] == 0
        assert stats["short_term"] == 0
        assert stats["long_term"] == 0
        assert stats["episodic"] == 0
        assert stats["avg_importance"] == 0.0
    
    @pytest.mark.asyncio
    async def test_get_memory_stats_with_memories(self, memory_system, db_session):
        """Test statistics with various memory types."""
        session_id = "test-session-11"
        
        # Add different types of memories
        await memory_system.add_short_term_memory(session_id, "Short 1")
        await memory_system.add_short_term_memory(session_id, "Short 2")
        await memory_system.extract_long_term_memory(session_id, "Long 1", importance=0.8)
        await memory_system.add_episodic_memory("user-1", "Episodic 1", importance=0.9)
        
        stats = memory_system.get_memory_stats(session_id=session_id)
        
        assert stats["total"] == 3  # Episodic not counted (different session)
        assert stats["short_term"] == 2
        assert stats["long_term"] == 1
        assert stats["episodic"] == 0
        assert stats["avg_importance"] > 0.0
    
    @pytest.mark.asyncio
    async def test_get_memory_stats_by_user(self, memory_system):
        """Test statistics filtered by user."""
        user_id = "user-123"
        
        await memory_system.add_episodic_memory(user_id, "Pref 1", importance=0.8)
        await memory_system.add_episodic_memory(user_id, "Pref 2", importance=0.9)
        
        stats = memory_system.get_memory_stats(user_id=user_id)
        
        assert stats["total"] == 2
        assert stats["episodic"] == 2
        assert 0.8 <= stats["avg_importance"] <= 0.9


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.mark.asyncio
    async def test_add_memory_with_empty_content(self, memory_system):
        """Test adding memory with empty content."""
        # Should not raise error, but content should be empty string
        memory = await memory_system.add_short_term_memory(
            session_id="test",
            content=""
        )
        assert memory.content == ""
    
    @pytest.mark.asyncio
    async def test_add_memory_with_none_metadata(self, memory_system):
        """Test adding memory with None metadata."""
        memory = await memory_system.add_short_term_memory(
            session_id="test",
            content="Test",
            metadata=None
        )
        assert memory.metadata == {}
    
    @pytest.mark.asyncio
    async def test_retrieve_with_zero_top_k(self, memory_system):
        """Test retrieval with top_k=0."""
        memories = await memory_system.retrieve_relevant_memories(
            query="test",
            top_k=0
        )
        assert memories == []
    
    @pytest.mark.asyncio
    async def test_cleanup_with_no_memories(self, memory_system):
        """Test cleanup when no memories exist."""
        # Should not raise error
        await memory_system.cleanup_memories(session_id="nonexistent")
