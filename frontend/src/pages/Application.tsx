import React from 'react';
import { ChatProvider } from '../context/ChatContext';
import Sidebar from '../components/layout/Sidebar';
import ChatInterface from '../components/chat/ChatInterface';
import DocumentPanel from '../components/documents/DocumentPanel';

const ApplicationContent: React.FC = () => {
  return (
    <div className="flex h-[100dvh] w-full bg-canvas overflow-hidden text-primary font-sans transition-colors">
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
