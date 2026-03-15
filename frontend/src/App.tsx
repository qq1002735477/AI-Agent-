import React from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { AppProvider } from './context/AppContext';
import ChatPage from './pages/ChatPage';
import AgentsPage from './pages/AgentsPage';
import MemoriesPage from './pages/MemoriesPage';
import WorkflowsPage from './pages/WorkflowsPage';
import PluginsPage from './pages/PluginsPage';
import PlanningPage from './pages/PlanningPage';
import './App.css';

const App: React.FC = () => {
  return (
    <AppProvider>
      <BrowserRouter>
        <div className="app">
          <nav className="navbar">
            <h1>AI Agent 平台</h1>
            <div className="nav-links">
              <Link to="/">对话</Link>
              <Link to="/agents">Agent 管理</Link>
              <Link to="/memories">记忆系统</Link>
              <Link to="/workflows">工作流</Link>
              <Link to="/plugins">插件</Link>
              <Link to="/planning">规划与反思</Link>
            </div>
          </nav>
          <main className="main-content">
            <Routes>
              <Route path="/" element={<ChatPage />} />
              <Route path="/agents" element={<AgentsPage />} />
              <Route path="/memories" element={<MemoriesPage />} />
              <Route path="/workflows" element={<WorkflowsPage />} />
              <Route path="/plugins" element={<PluginsPage />} />
              <Route path="/planning" element={<PlanningPage />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AppProvider>
  );
};

export default App;
