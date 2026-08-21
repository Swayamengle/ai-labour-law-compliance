import React from 'react';
import { ChatProvider } from '../context/ChatContext';
import Sidebar from '../components/layout/Sidebar';
import ChatInterface from '../components/chat/ChatInterface';
import DocumentPanel from '../components/documents/DocumentPanel';

const ApplicationContent: React.FC = () => {
  return (
    <div className="flex h-screen bg-white dark:bg-slate-900 overflow-hidden text-slate-800 dark:text-slate-200 font-sans transition-colors">
      <Sidebar />
      <ChatInterface />
      <DocumentPanel />
    </div>
  );
};

const Application: React.FC = () => {
  return (
    <ChatProvider>
      <ApplicationContent />
    </ChatProvider>
  );
};

export default Application;
