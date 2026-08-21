import React from 'react';
import { ChatProvider } from '../context/ChatContext';
import Sidebar from '../components/layout/Sidebar';
import ChatInterface from '../components/chat/ChatInterface';
import DocumentPanel from '../components/documents/DocumentPanel';

const ApplicationContent: React.FC = () => {
  return (
    <div className="flex h-screen bg-white overflow-hidden text-slate-800 font-sans">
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
