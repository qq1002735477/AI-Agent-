import React, { createContext, useContext, useState, ReactNode } from 'react';
import { Agent, Session, Message } from '../api/client';

interface AppContextType {
  agents: Agent[];
  setAgents: (agents: Agent[]) => void;
  currentAgent: Agent | null;
  setCurrentAgent: (agent: Agent | null) => void;
  sessions: Session[];
  setSessions: (sessions: Session[]) => void;
  currentSession: Session | null;
  setCurrentSession: (session: Session | null) => void;
  messages: Message[];
  setMessages: (messages: Message[]) => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [currentAgent, setCurrentAgent] = useState<Agent | null>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [currentSession, setCurrentSession] = useState<Session | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);

  return (
    <AppContext.Provider
      value={{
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
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within AppProvider');
  }
  return context;
};
