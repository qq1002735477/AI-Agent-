import React, { useState, useEffect } from 'react';
import { planningAPI, reflectionAPI, Plan, Reflection } from '../api/client';
import './PlanningPage.css';

const PlanningPage: React.FC = () => {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [reflections, setReflections] = useState<Reflection[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [taskInput, setTaskInput] = useState('');
  const [activeTab, setActiveTab] = useState<'planning' | 'reflection'>('planning');

  useEffect(() => {
    loadReflections();
  }, []);

  const loadReflections = async () => {
    setLoading(true);
    try {
      const response = await reflectionAPI.list();
      setReflections(response.data);
    } catch (err: any) {
      setError('加载反思记录失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreatePlan = async () => {
    if (!taskInput.trim()) return;

    setLoading(true);
    setError(null);
    try {
      const response = await planningAPI.create(taskInput);
      setPlans([response.data, ...plans]);
      setTaskInput('');
    } catch (err: any) {
      setError('创建计划失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExecutePlan = async (planId: string) => {
    try {
      await planningAPI.execute(planId);
      alert('计划执行成功');
    } catch (err: any) {
      setError('执行计划失败: ' + err.message);
    }
  };

  return (
    <div className="planning-page">
      <h2>规划与反思</h2>

      <div className="tabs">
        <button
          className={activeTab === 'planning' ? 'active' : ''}
          onClick={() => setActiveTab('planning')}
        >
          规划
        </button>
        <button
          className={activeTab === 'reflection' ? 'active' : ''}
          onClick={() => setActiveTab('reflection')}
        >
          反思
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {activeTab === 'planning' && (
        <div className="planning-section">
          <div className="create-plan">
            <textarea
              value={taskInput}
              onChange={(e) => setTaskInput(e.target.value)}
              placeholder="输入任务描述..."
              rows={4}
            />
            <button onClick={handleCreatePlan} disabled={loading || !taskInput.trim()}>
              创建计划
            </button>
          </div>

          <div className="plans-list">
            {plans.length === 0 ? (
              <div className="no-data">暂无计划</div>
            ) : (
              plans.map(plan => (
                <div key={plan.id} className="plan-card">
                  <h3>{plan.task}</h3>
                  <div className="plan-status">状态: {plan.status}</div>
                  <div className="subtasks">
                    <h4>子任务:</h4>
                    {plan.sub_tasks.map((subtask: any, index: number) => (
                      <div key={index} className="subtask">
                        {index + 1}. {subtask.description || subtask}
                      </div>
                    ))}
                  </div>
                  <button onClick={() => handleExecutePlan(plan.id)}>执行计划</button>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {activeTab === 'reflection' && (
        <div className="reflection-section">
          {loading ? (
            <div className="loading">加载中...</div>
          ) : reflections.length === 0 ? (
            <div className="no-data">暂无反思记录</div>
          ) : (
            <div className="reflections-list">
              {reflections.map(reflection => (
                <div key={reflection.id} className="reflection-card">
                  <h3>{reflection.task}</h3>
                  <div className="reflection-score">
                    成功评分: {(reflection.success_score * 100).toFixed(0)}%
                  </div>
                  <div className="reflection-section-content">
                    <h4>识别的问题:</h4>
                    <ul>
                      {reflection.identified_issues.map((issue, index) => (
                        <li key={index}>{issue}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="reflection-section-content">
                    <h4>改进建议:</h4>
                    <ul>
                      {reflection.improvement_suggestions.map((suggestion, index) => (
                        <li key={index}>{suggestion}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="reflection-time">
                    {new Date(reflection.timestamp * 1000).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default PlanningPage;
