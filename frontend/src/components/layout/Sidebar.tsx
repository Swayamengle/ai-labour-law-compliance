import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useChat } from '../../context/ChatContext';
import { useAuth } from '../../context/AuthContext';
import { MessageSquarePlus, MessageSquare, LogOut, Search, Loader2 } from 'lucide-react';

const Sidebar: React.FC = () => {
  const { chats, activeChatId, setActiveChatId, createNewChat, isLoadingChats } = useChat();
  const { user, logout } = useAuth();
  const [isCreating, setIsCreating] = useState(false);

  const handleNewChat = async () => {
    setIsCreating(true);
    await createNewChat();
    setIsCreating(false);
  };

  return (
    <div className="w-64 border-r border-slate-200 bg-slate-50 flex flex-col h-full">
      {/* Header & New Chat */}
      <div className="p-4 border-b border-slate-200">
        <div className="flex items-center gap-2 text-primary font-bold text-xl mb-4">
          <span className="text-accent text-2xl">§</span>
          <span>Legal AI</span>
        </div>
        <button
          onClick={handleNewChat}
          disabled={isCreating}
          className="w-full flex items-center justify-center gap-2 bg-primary hover:bg-primary-light text-white px-4 py-2 rounded-md font-medium transition-colors disabled:opacity-50"
        >
          {isCreating ? <Loader2 className="w-4 h-4 animate-spin" /> : <MessageSquarePlus className="w-4 h-4" />}
          New Analysis
        </button>
      </div>

      {/* Search (visual only for now) */}
      <div className="px-4 py-3 border-b border-slate-200">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            placeholder="Search history..."
            className="w-full bg-white border border-slate-200 rounded-md py-2 pl-9 pr-3 text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent"
          />
        </div>
      </div>

      {/* Chat List */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {isLoadingChats ? (
          <div className="flex justify-center p-4">
            <Loader2 className="w-5 h-5 animate-spin text-slate-400" />
          </div>
        ) : chats.length === 0 ? (
          <div className="text-center text-sm text-slate-500 mt-4 p-4">
            No previous chats. Start a new analysis.
          </div>
        ) : (
          chats.map((chat) => (
            <button
              key={chat.id}
              onClick={() => setActiveChatId(chat.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-md text-left text-sm transition-colors ${
                activeChatId === chat.id
                  ? 'bg-blue-100 text-blue-900 font-medium'
                  : 'text-slate-700 hover:bg-slate-200'
              }`}
            >
              <MessageSquare className={`w-4 h-4 flex-shrink-0 ${activeChatId === chat.id ? 'text-accent' : 'text-slate-400'}`} />
              <span className="truncate">{chat.title || 'New Conversation'}</span>
            </button>
          ))
        )}
      </div>

      {/* User Profile Footer */}
      <div className="p-4 border-t border-slate-200 bg-white">
        <div className="flex items-center justify-between">
          <div className="flex flex-col overflow-hidden">
            <span className="text-sm font-semibold text-slate-800 truncate">{user?.full_name}</span>
            <span className="text-xs text-slate-500 truncate">{user?.email}</span>
            {user?.email === 'swayam.mengle@gmail.com' && (
              <Link to="/admin" className="text-xs text-accent hover:text-accent-hover font-medium mt-1">
                Admin Dashboard
              </Link>
            )}
          </div>
          <button
            onClick={logout}
            className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-md transition-colors"
            title="Log out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
