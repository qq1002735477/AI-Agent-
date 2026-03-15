import React from 'react';
import { Agent } from '../api/client';
import './AgentSelector.css';

interface AgentSelectorProps {
  agents: Agent[];
  currentAgent: Agent | null;
  onSelectAgent: (agent: Agent) => void;
}

const AgentSelector: React.FC<AgentSelectorProps> = ({
  agents,
  currentAgent,
  onSelectAgent
}) => {
  return (
    <div className="agent-selector">
      <label>选择 Agent:</label>
      <select
        value={currentAgent?.id || ''}
        onChange={(e) => {
          const agent = agents.find(a => a.id === e.target.value);
          if (agent) onSelectAgent(agent);
        }}
      >
        <option value="">请选择...</option>
        {agents.map(agent => (
          <option key={agent.id} value={agent.id}>
            {agent.name}
          </option>
        ))}
      </select>
    </div>
  );
};

export default AgentSelector;
