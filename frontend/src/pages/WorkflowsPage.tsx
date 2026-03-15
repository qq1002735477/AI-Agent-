import React, { useState, useEffect } from 'react';
import { workflowAPI, Workflow } from '../api/client';
import './WorkflowsPage.css';

const WorkflowsPage: React.FC = () => {
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showEditor, setShowEditor] = useState(false);
  const [currentWorkflow, setCurrentWorkflow] = useState<Partial<Workflow>>({
    name: '',
    description: '',
    nodes: [],
    start_node: ''
  });

  useEffect(() => {
    loadWorkflows();
  }, []);

  const loadWorkflows = async () => {
    setLoading(true);
    try {
      const response = await workflowAPI.list();
      setWorkflows(response.data);
    } catch (err: any) {
      setError('加载工作流失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      await workflowAPI.create(currentWorkflow);
      await loadWorkflows();
      setShowEditor(false);
      setCurrentWorkflow({ name: '', description: '', nodes: [], start_node: '' });
    } catch (err: any) {
      setError('保存工作流失败: ' + err.message);
    }
  };

  const handleExecute = async (workflowId: string) => {
    const input = prompt('输入工作流输入数据:');
    if (!input) return;

    try {
      await workflowAPI.execute(workflowId, input);
      alert('工作流执行成功');
    } catch (err: any) {
      setError('执行工作流失败: ' + err.message);
    }
  };

  return (
    <div className="workflows-page">
      <div className="page-header">
        <h2>工作流编排</h2>
        <button onClick={() => setShowEditor(true)}>创建工作流</button>
      </div>

      {error && <div className="error">{error}</div>}

      {showEditor && (
        <div className="workflow-editor-modal">
          <div className="workflow-editor">
            <h3>工作流编辑器</h3>
            <div className="form-group">
              <label>名称</label>
              <input
                type="text"
                value={currentWorkflow.name}
                onChange={(e) => setCurrentWorkflow({ ...currentWorkflow, name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>描述</label>
              <textarea
                value={currentWorkflow.description}
                onChange={(e) => setCurrentWorkflow({ ...currentWorkflow, description: e.target.value })}
                rows={3}
              />
            </div>
            <div className="workflow-canvas">
              <p>可视化编辑器 - 简化版本</p>
              <p>拖拽节点和连接功能需要使用专门的图形库（如 React Flow）</p>
            </div>
            <div className="form-actions">
              <button onClick={handleSave}>保存</button>
              <button onClick={() => setShowEditor(false)}>取消</button>
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : (
        <div className="workflows-list">
          {workflows.length === 0 ? (
            <div className="no-data">暂无工作流</div>
          ) : (
            workflows.map(workflow => (
              <div key={workflow.id} className="workflow-card">
                <h3>{workflow.name}</h3>
                <p>{workflow.description}</p>
                <div className="workflow-info">
                  <span>节点数: {workflow.nodes.length}</span>
                  <span>起始节点: {workflow.start_node}</span>
                </div>
                <button onClick={() => handleExecute(workflow.id)}>执行</button>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default WorkflowsPage;
