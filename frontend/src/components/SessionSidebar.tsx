import React from 'react';
import { Session } from '../api/client';
import './SessionSidebar.css';

interface SessionSidebarProps {
  sessions: Session[];
  currentSession: Session | null;
  onSelectSession: (sessionId: string) => void;
}

const SessionSidebar: React.FC<SessionSidebarProps> = ({
  sessions,
  currentSession,
  onSelectSession
}) => {
  return (
    <div className="session-sidebar">
      <h3>历史会话</h3>
      <div className="session-list">
        {sessions.length === 0 ? (
          <div className="no-sessions">暂无会话</div>
        ) : (
          sessions.map(session => (
            <div
              key={session.id}
              className={`session-item ${currentSession?.id === session.id ? 'active' : ''}`}
              onClick={() => onSelectSession(session.id)}
            >
              <div className="session-title">会话 {session.id.slice(0, 8)}</div>
              <div className="session-time">
                {new Date(session.created_at * 1000).toLocaleString()}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default SessionSidebar;
