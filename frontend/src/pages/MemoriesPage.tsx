import React, { useState, useEffect } from 'react';
import { memoryAPI, Memory } from '../api/client';
import './MemoriesPage.css';

const MemoriesPage: React.FC = () => {
  const [memories, setMemories] = useState<Memory[]>([]);
  const [sessionId, setSessionId] = useState('');
  const [memoryType, setMemoryType] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMemories = async () => {
    if (!sessionId) return;
    
    setLoading(true);
    setError(null);
    try {
      const response = await memoryAPI.list(sessionId, memoryType || undefined);
      setMemories(response.data);
    } catch (err: any) {
      setError('加载记忆失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const filteredMemories = memories.filter(m =>
    m.content.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="memories-page">
      <h2>记忆系统</h2>
      
      <div className="memories-controls">
        <input
          type="text"
          placeholder="输入会话 ID"
          value={sessionId}
          onChange={(e) => setSessionId(e.target.value)}
        />
        <select value={memoryType} onChange={(e) => setMemoryType(e.target.value)}>
          <option value="">所有类型</option>
          <option value="short_term">短期记忆</option>
          <option value="long_term">长期记忆</option>
          <option value="episodic">情景记忆</option>
        </select>
        <button onClick={loadMemories} disabled={!sessionId || loading}>
          加载记忆
        </button>
      </div>

      <div className="search-box">
        <input
          type="text"
          placeholder="搜索记忆内容..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      {error && <div className="error">{error}</div>}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : (
        <div className="memories-list">
          {filteredMemories.length === 0 ? (
            <div className="no-data">暂无记忆数据</div>
          ) : (
            filteredMemories.map(memory => (
              <div key={memory.id} className="memory-card">
                <div className="memory-header">
                  <span className={`memory-type ${memory.memory_type}`}>
                    {memory.memory_type}
                  </span>
                  <span className="memory-importance">
                    重要性: {memory.importance.toFixed(2)}
                  </span>
                </div>
                <div className="memory-content">{memory.content}</div>
                <div className="memory-time">
                  {new Date(memory.timestamp * 1000).toLocaleString()}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default MemoriesPage;
