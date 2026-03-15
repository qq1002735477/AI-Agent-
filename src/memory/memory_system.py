"""Memory system for AI Agent platform.

This module implements short-term, long-term, and episodic memory management
with Chroma vector database integration for semantic search.
"""

import uuid
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False


# Thread-safe timestamp generator
_timestamp_lock = threading.Lock()
_last_timestamp = [0.0]


def _get_unique_timestamp() -> float:
    """Get a unique timestamp with guaranteed uniqueness."""
    with _timestamp_lock:
        current_time = time.time()
        if current_time <= _last_timestamp[0]:
            current_time = _last_timestamp[0] + 0.000001
        _last_timestamp[0] = current_time
        return current_time


class Memory(BaseModel):
    """Memory data class representing a single memory entry."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    memory_type: str
    importance: float = 0.5
    timestamp: float = Field(default_factory=_get_unique_timestamp)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_encoders = {datetime: lambda v: v.timestamp()}


class MemorySystem:
    """Memory system managing short-term, long-term, and episodic memories."""
    
    def __init__(self, db_session: Session, chroma_client: Optional[Any] = None, collection_name: str = "agent_memories"):
        self.db = db_session
        self.short_term_capacity = 10
        self.long_term_capacity = 1000
        
        if chroma_client is None and CHROMA_AVAILABLE:
            self.chroma_client = chromadb.Client(Settings(anonymized_telemetry=False, allow_reset=True))
        else:
            self.chroma_client = chroma_client
        
        if self.chroma_client:
            self.collection = self.chroma_client.get_or_create_collection(name=collection_name, metadata={"description": "Agent memory storage"})
        else:
            self.collection = None
    
    async def add_short_term_memory(self, session_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Memory:
        """Add a short-term memory entry."""
        from src.database.models import MemoryModel
        memory = Memory(content=content, memory_type="short_term", importance=0.5, metadata=metadata or {})
        db_memory = MemoryModel(id=memory.id, session_id=session_id, content=memory.content, memory_type=memory.memory_type, importance=memory.importance, memory_metadata=memory.metadata, created_at=datetime.fromtimestamp(memory.timestamp))
        self.db.add(db_memory)
        self.db.commit()
        await self._cleanup_short_term_memories(session_id)
        return memory
    
    async def _cleanup_short_term_memories(self, session_id: str):
        """Remove oldest short-term memories when capacity is exceeded."""
        from src.database.models import MemoryModel
        memories = self.db.query(MemoryModel).filter_by(session_id=session_id, memory_type="short_term").order_by(MemoryModel.created_at.desc(), MemoryModel.id.desc()).all()
        if len(memories) > self.short_term_capacity:
            excess_memories = memories[self.short_term_capacity:]
            for mem in excess_memories:
                self.db.delete(mem)
            self.db.commit()
    
    async def extract_long_term_memory(self, session_id: str, content: str, importance: float = 0.7, metadata: Optional[Dict[str, Any]] = None) -> Memory:
        """Extract and store a long-term memory."""
        from src.database.models import MemoryModel
        memory = Memory(content=content, memory_type="long_term", importance=importance, metadata=metadata or {})
        db_memory = MemoryModel(id=memory.id, session_id=session_id, content=memory.content, memory_type=memory.memory_type, importance=memory.importance, memory_metadata=memory.metadata, created_at=datetime.fromtimestamp(memory.timestamp))
        self.db.add(db_memory)
        self.db.commit()
        if self.collection:
            self.collection.add(ids=[memory.id], documents=[memory.content], metadatas=[{"session_id": session_id, "memory_type": memory.memory_type, "importance": memory.importance, "timestamp": memory.timestamp}])
        await self._cleanup_long_term_memories(session_id)
        return memory
    
    async def _cleanup_long_term_memories(self, session_id: str):
        """Remove least important long-term memories when capacity is exceeded."""
        from src.database.models import MemoryModel
        memories = self.db.query(MemoryModel).filter_by(session_id=session_id, memory_type="long_term").order_by(MemoryModel.importance.desc()).all()
        if len(memories) > self.long_term_capacity:
            excess_memories = memories[self.long_term_capacity:]
            for mem in excess_memories:
                if self.collection:
                    try:
                        self.collection.delete(ids=[mem.id])
                    except Exception:
                        pass
                self.db.delete(mem)
            self.db.commit()
    
    async def add_episodic_memory(self, user_id: str, content: str, importance: float = 0.8, metadata: Optional[Dict[str, Any]] = None) -> Memory:
        """Add an episodic memory (user preferences, habits, personal info)."""
        from src.database.models import MemoryModel
        memory = Memory(content=content, memory_type="episodic", importance=importance, metadata=metadata or {})
        db_memory = MemoryModel(id=memory.id, session_id=None, user_id=user_id, content=memory.content, memory_type=memory.memory_type, importance=memory.importance, memory_metadata=memory.metadata, created_at=datetime.fromtimestamp(memory.timestamp))
        self.db.add(db_memory)
        self.db.commit()
        if self.collection:
            self.collection.add(ids=[memory.id], documents=[memory.content], metadatas=[{"user_id": user_id, "memory_type": memory.memory_type, "importance": memory.importance, "timestamp": memory.timestamp}])
        return memory
    
    async def retrieve_relevant_memories(self, query: str, session_id: Optional[str] = None, user_id: Optional[str] = None, memory_types: Optional[List[str]] = None, top_k: int = 5) -> List[Memory]:
        """Retrieve relevant memories using semantic search."""
        from src.database.models import MemoryModel
        if top_k == 0 or not self.collection:
            return []
        where_clause = {}
        if memory_types:
            where_clause["memory_type"] = {"$in": memory_types}
        try:
            results = self.collection.query(query_texts=[query], n_results=top_k, where=where_clause if where_clause else None)
        except Exception:
            return []
        if not results["ids"] or not results["ids"][0]:
            return []
        memory_ids = results["ids"][0]
        db_query = self.db.query(MemoryModel).filter(MemoryModel.id.in_(memory_ids))
        if session_id:
            db_query = db_query.filter(MemoryModel.session_id == session_id)
        if user_id:
            db_query = db_query.filter(MemoryModel.user_id == user_id)
        db_memories = db_query.all()
        memories = []
        for db_mem in db_memories:
            memory = Memory(id=db_mem.id, content=db_mem.content, memory_type=db_mem.memory_type, importance=db_mem.importance, timestamp=db_mem.created_at.timestamp(), metadata=db_mem.memory_metadata or {})
            memories.append(memory)
        ranked_memories = self._rank_memories(memories)
        return ranked_memories[:top_k]
    
    def _rank_memories(self, memories: List[Memory]) -> List[Memory]:
        """Rank memories by importance and recency."""
        now = datetime.now().timestamp()
        def calculate_score(memory: Memory) -> float:
            age_days = (now - memory.timestamp) / 86400
            time_decay = 0.5 ** (age_days / 30)
            score = (0.7 * memory.importance) + (0.3 * time_decay)
            return score
        ranked = sorted(memories, key=calculate_score, reverse=True)
        return ranked
    
    async def cleanup_memories(self, session_id: str):
        """Clean up memories for a specific session."""
        await self._cleanup_short_term_memories(session_id)
        await self._cleanup_long_term_memories(session_id)
    
    def get_memory_stats(self, session_id: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get memory statistics."""
        from src.database.models import MemoryModel
        query = self.db.query(MemoryModel)
        if session_id:
            query = query.filter(MemoryModel.session_id == session_id)
        if user_id:
            query = query.filter(MemoryModel.user_id == user_id)
        memories = query.all()
        if not memories:
            return {"total": 0, "short_term": 0, "long_term": 0, "episodic": 0, "avg_importance": 0.0}
        stats = {
            "total": len(memories),
            "short_term": sum(1 for m in memories if m.memory_type == "short_term"),
            "long_term": sum(1 for m in memories if m.memory_type == "long_term"),
            "episodic": sum(1 for m in memories if m.memory_type == "episodic"),
            "avg_importance": sum(m.importance for m in memories) / len(memories)
        }
        return stats
