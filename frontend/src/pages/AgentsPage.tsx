import React, { useState, useEffect } from 'react';
import { agentAPI, Agent } from '../api/client';
import './AgentsPage.css';

const AgentsPage: React.FC = () => {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [editingAgent, setEditingAgent] = useState<Agent | null>(null);
  const [formData, setFormData] = useState<Partial<Agent>>({
    name: '',
    description: '',
    system_prompt: '',
    temperature: 0.7,
    max_tokens: 2000,
    model_name: 'gpt-3.5-turbo',
    tool_ids: [],
    memory_type: 'buffer',
    memory_capacity: 1000,
    enable_planning: false,
    enable_reflection: false
  });

  useEffect(() => {
    loadAgents();
  }, []);

  const loadAgents = async () => {
    setLoading(true);
    try {
      const response = await agentAPI.list();
      setAgents(response.data);
    } catch (err: any) {
      setError('加载 Agent 列表失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      if (editingAgent) {
        await agentAPI.update(editingAgent.id, formData);
      } else {
        await agentAPI.create(formData);
      }
      await loadAgents();
      setShowForm(false);
      setEditingAgent(null);
      resetForm();
    } catch (err: any) {
      setError('保存 Agent 失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (agent: Agent) => {
    setEditingAgent(agent);
    setFormData(agent);
    setShowForm(true);
  };

  const handleDelete = async (id: string) => {
    if (!confirm('确定要删除这个 Agent 吗？')) return;
    
    try {
      await agentAPI.delete(id);
      await loadAgents();
    } catch (err: any) {
      setError('删除 Agent 失败: ' + err.message);
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      system_prompt: '',
      temperature: 0.7,
      max_tokens: 2000,
      model_name: 'gpt-3.5-turbo',
      tool_ids: [],
      memory_type: 'buffer',
      memory_capacity: 1000,
      enable_planning: false,
      enable_reflection: false
    });
  };

  return (
    <div className="agents-page">
      <div className="page-header">
        <h2>Agent 管理</h2>
        <button onClick={() => { setShowForm(true); setEditingAgent(null); resetForm(); }}>
          创建 Agent
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {showForm && (
        <div className="agent-form-modal">
          <div className="agent-form">
            <h3>{editingAgent ? '编辑 Agent' : '创建 Agent'}</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>名称*</label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label>描述</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  rows={3}
                />
              </div>
              <div className="form-group">
                <label>系统提示词*</label>
                <textarea
                  value={formData.system_prompt}
                  onChange={(e) => setFormData({ ...formData, system_prompt: e.target.value })}
                  rows={5}
                  required
                />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>温度 (0-2)</label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="2"
                    value={formData.temperature}
                    onChange={(e) => setFormData({ ...formData, temperature: parseFloat(e.target.value) })}
                  />
                </div>
                <div className="form-group">
                  <label>最大令牌数</label>
                  <input
                    type="number"
                    value={formData.max_tokens}
                    onChange={(e) => setFormData({ ...formData, max_tokens: parseInt(e.target.value) })}
                  />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>模型</label>
                  <select
                    value={formData.model_name}
                    onChange={(e) => setFormData({ ...formData, model_name: e.target.value })}
                  >
                    <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                    <option value="gpt-4">GPT-4</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>记忆类型</label>
                  <select
                    value={formData.memory_type}
                    onChange={(e) => setFormData({ ...formData, memory_type: e.target.value })}
                  >
                    <option value="buffer">Buffer</option>
                    <option value="summary">Summary</option>
                    <option value="vector">Vector</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label>
                  <input
                    type="checkbox"
                    checked={formData.enable_planning}
                    onChange={(e) => setFormData({ ...formData, enable_planning: e.target.checked })}
                  />
                  启用规划
                </label>
              </div>
              <div className="form-group">
                <label>
                  <input
                    type="checkbox"
                    checked={formData.enable_reflection}
                    onChange={(e) => setFormData({ ...formData, enable_reflection: e.target.checked })}
                  />
                  启用反思
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" disabled={loading}>保存</button>
                <button type="button" onClick={() => { setShowForm(false); setEditingAgent(null); }}>
                  取消
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {loading && !showForm ? (
        <div className="loading">加载中...</div>
      ) : (
        <div className="agents-list">
          {agents.map(agent => (
            <div key={agent.id} className="agent-card">
              <h3>{agent.name}</h3>
              <p>{agent.description}</p>
              <div className="agent-details">
                <span>模型: {agent.model_name}</span>
                <span>温度: {agent.temperature}</span>
                <span>记忆: {agent.memory_type}</span>
              </div>
              <div className="agent-actions">
                <button onClick={() => handleEdit(agent)}>编辑</button>
                <button onClick={() => handleDelete(agent.id)}>删除</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default AgentsPage;
