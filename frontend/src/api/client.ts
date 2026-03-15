import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
});

export interface Agent {
  id: string;
  name: string;
  description: string;
  system_prompt: string;
  temperature: number;
  max_tokens: number;
  model_name: string;
  tool_ids: string[];
  memory_type: string;
  memory_capacity: number;
  enable_planning: boolean;
  enable_reflection: boolean;
}

export interface Session {
  id: string;
  agent_id: string;
  created_at: number;
  last_active_at: number;
}

export interface Message {
  id: string;
  session_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: number;
}

export interface Memory {
  id: string;
  content: string;
  memory_type: 'short_term' | 'long_term' | 'episodic';
  importance: number;
  timestamp: number;
}

export interface Workflow {
  id: string;
  name: string;
  description: string;
  nodes: any[];
  start_node: string;
}

export interface Plugin {
  name: string;
  version: string;
  description: string;
  enabled: boolean;
}

export interface Template {
  name: string;
  description: string;
  template: string;
  variables: string[];
}

export interface Plan {
  id: string;
  task: string;
  sub_tasks: any[];
  status: string;
}

export interface Reflection {
  id: string;
  task: string;
  success_score: number;
  identified_issues: string[];
  improvement_suggestions: string[];
  timestamp: number;
}

export const agentAPI = {
  list: () => apiClient.get<Agent[]>('/agents'),
  get: (id: string) => apiClient.get<Agent>(`/agents/${id}`),
  create: (agent: Partial<Agent>) => apiClient.post<Agent>('/agents', agent),
  update: (id: string, updates: Partial<Agent>) => apiClient.put<Agent>(`/agents/${id}`, updates),
  delete: (id: string) => apiClient.delete(`/agents/${id}`)
};

export const sessionAPI = {
  create: (agent_id: string) => apiClient.post<{ session_id: string }>('/sessions', { agent_id }),
  getMessages: (session_id: string) => apiClient.get<Message[]>(`/sessions/${session_id}/messages`),
  sendMessage: (session_id: string, message: string) => 
    apiClient.post(`/sessions/${session_id}/messages`, { message }),
  delete: (session_id: string) => apiClient.delete(`/sessions/${session_id}`)
};

export const memoryAPI = {
  list: (session_id: string, memory_type?: string) => 
    apiClient.get<Memory[]>(`/sessions/${session_id}/memories`, { params: { memory_type } }),
  add: (session_id: string, memory: Partial<Memory>) => 
    apiClient.post(`/sessions/${session_id}/memories`, memory)
};

export const workflowAPI = {
  list: () => apiClient.get<Workflow[]>('/workflows'),
  create: (workflow: Partial<Workflow>) => apiClient.post<Workflow>('/workflows', workflow),
  execute: (workflow_id: string, input_data: string) => 
    apiClient.post(`/workflows/${workflow_id}/execute`, { input_data })
};

export const pluginAPI = {
  list: () => apiClient.get<Plugin[]>('/plugins'),
  enable: (name: string) => apiClient.post(`/plugins/${name}/enable`),
  disable: (name: string) => apiClient.post(`/plugins/${name}/disable`),
  reload: (name: string) => apiClient.post(`/plugins/${name}/reload`)
};

export const templateAPI = {
  list: () => apiClient.get<Template[]>('/templates'),
  create: (template: Partial<Template>) => apiClient.post<Template>('/templates', template),
  render: (name: string, variables: Record<string, any>) => 
    apiClient.post(`/templates/${name}/render`, { variables })
};

export const planningAPI = {
  create: (task: string) => apiClient.post<Plan>('/planning/create', { task }),
  execute: (plan_id: string) => apiClient.post(`/planning/${plan_id}/execute`)
};

export const reflectionAPI = {
  list: (task_query?: string) => 
    apiClient.get<Reflection[]>('/reflections', { params: { task_query } })
};

export const codeAPI = {
  execute: (code: string) => apiClient.post('/code/execute', { code })
};

export default apiClient;
