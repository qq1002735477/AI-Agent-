import React, { useState, useEffect, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { agentAPI, sessionAPI } from '../api/client';
import MessageList from '../components/MessageList';
import MessageInput from '../components/MessageInput';
import SessionSidebar from '../components/SessionSidebar';
import AgentSelector from '../components/AgentSelector';
import './ChatPage.css';

const ChatPage: React.FC = () => {
  const {
    agents,
    setAgents,
    currentAgent,
    setCurrentAgent,
    sessions,
    setSessions,
    currentSession,
    setCurrentSession,
    messages,
    setMessages
  } = useApp();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    loadAgents();
  }, []);

  useEffect(() => {
    if (currentSession) {
      loadMessages();
      connectWebSocket();
    }
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [currentSession]);

  const loadAgents = async () => {
    try {
      const response = await agentAPI.list();
      setAgents(response.data);
      if (response.data.length > 0 && !currentAgent) {
        setCurrentAgent(response.data[0]);
      }
    } catch (err: any) {
      setError('加载 Agent 列表失败: ' + err.message);
    }
  };

  const loadMessages = async () => {
    if (!currentSession) return;
    try {
      const response = await sessionAPI.getMessages(currentSession.id);
      setMessages(response.data);
    } catch (err: any) {
      setError('加载消息历史失败: ' + err.message);
    }
  };

  const connectWebSocket = () => {
    if (!currentSession) return;
    
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/chat/${currentSession.id}`);
    
    ws.onopen = () => {
      console.log('WebSocket connected');
    };
    
    ws.onmessage = (event) => {
      const chunk = event.data;
      setMessages(prev => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.role === 'assistant' && !lastMsg.id) {
          return [
            ...prev.slice(0, -1),
            { ...lastMsg, content: lastMsg.content + chunk }
          ];
        } else {
          return [
            ...prev,
            {
              id: '',
              session_id: currentSession.id,
              role: 'assistant',
              content: chunk,
              timestamp: Date.now() / 1000
            }
          ];
        }
      });
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setError('WebSocket 连接错误');
    };
    
    ws.onclose = () => {
      console.log('WebSocket disconnected');
    };
    
    wsRef.current = ws;
  };

  const handleCreateSession = async () => {
    if (!currentAgent) {
      setError('请先选择一个 Agent');
      return;
    }
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await sessionAPI.create(currentAgent.id);
      const newSession = {
        id: response.data.session_id,
        agent_id: currentAgent.id,
        created_at: Date.now() / 1000,
        last_active_at: Date.now() / 1000
      };
      setSessions([newSession, ...sessions]);
      setCurrentSession(newSession);
      setMessages([]);
    } catch (err: any) {
      setError('创建会话失败: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async (content: string) => {
    if (!currentSession || !wsRef.current) return;
    
    const userMessage = {
      id: Date.now().toString(),
      session_id: currentSession.id,
      role: 'user' as const,
      content,
      timestamp: Date.now() / 1000
    };
    
    setMessages(prev => [...prev, userMessage]);
    
    try {
      wsRef.current.send(content);
    } catch (err: any) {
      setError('发送消息失败: ' + err.message);
    }
  };

  const handleSelectSession = (sessionId: string) => {
    const session = sessions.find(s => s.id === sessionId);
    if (session) {
      setCurrentSession(session);
    }
  };

  return (
    <div className="chat-page">
      <SessionSidebar
        sessions={sessions}
        currentSession={currentSession}
        onSelectSession={handleSelectSession}
      />
      <div className="chat-main">
        <div className="chat-header">
          <AgentSelector
            agents={agents}
            currentAgent={currentAgent}
            onSelectAgent={setCurrentAgent}
          />
          <button onClick={handleCreateSession} disabled={loading || !currentAgent}>
            新建会话
          </button>
        </div>
        {error && <div className="error">{error}</div>}
        {currentSession ? (
          <>
            <MessageList messages={messages} />
            <MessageInput onSend={handleSendMessage} disabled={!wsRef.current} />
          </>
        ) : (
          <div className="no-session">
            <p>请创建或选择一个会话开始对话</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChatPage;
