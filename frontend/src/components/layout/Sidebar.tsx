import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useChat } from '../../context/ChatContext';
import { useAuth } from '../../context/AuthContext';
import { MessageSquarePlus, MessageSquare, Search, Loader2, Settings, MoreVertical, Trash2, Check } from 'lucide-react';
import SettingsModal from '../settings/SettingsModal';

const Sidebar: React.FC = () => {
  const { chats, activeChatId, setActiveChatId, createNewChat, isLoadingChats, deleteChat, renameChat, newAnalysisToastVisible } = useChat();
  const { user } = useAuth();
  const [isCreating, setIsCreating] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  
  const [openDropdownId, setOpenDropdownId] = useState<number | null>(null);
  const [chatToDelete, setChatToDelete] = useState<number | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  
  const [editingChatId, setEditingChatId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [isRenaming, setIsRenaming] = useState(false);

  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setOpenDropdownId(null);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleNewChat = async () => {
    setIsCreating(true);
    await createNewChat();
    setIsCreating(false);
  };

  const confirmDelete = async () => {
    if (chatToDelete === null) return;
    setIsDeleting(true);
    await deleteChat(chatToDelete);
    setIsDeleting(false);
    setChatToDelete(null);
  };

  const handleRename = async () => {
    if (editingChatId === null || !editTitle.trim()) return;
    setIsRenaming(true);
    await renameChat(editingChatId, editTitle.trim());
    setIsRenaming(false);
    setEditingChatId(null);
  };

  const filteredChats = chats.filter(chat => {
    const title = chat.title || 'New Conversation';
    return title.toLowerCase().includes(searchQuery.toLowerCase());
  });

  return (
    <div className="w-64 border-r border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 flex flex-col h-full transition-colors relative">
      
      {/* Toast Notification for Bug 4 */}
      {newAnalysisToastVisible && (
        <div className="absolute top-4 left-1/2 -translate-x-1/2 bg-slate-800 dark:bg-slate-700 text-white text-xs px-3 py-1.5 rounded-full shadow-lg z-50 animate-fade-in pointer-events-none whitespace-nowrap">
          Already in a new analysis.
        </div>
      )}

      {/* Header & New Chat */}
      <div className="p-4 border-b border-slate-200 dark:border-slate-700">
        <div className="flex items-center gap-2 text-primary dark:text-white font-bold text-xl mb-4">
          <span className="text-accent text-2xl">§</span>
          <span>Legal AI</span>
        </div>
        <button
          onClick={handleNewChat}
          disabled={isCreating}
          className="w-full flex items-center justify-center gap-2 bg-primary hover:bg-primary-light text-white px-4 py-2 rounded-md font-medium transition-colors disabled:opacity-50 border border-transparent dark:border-slate-600 dark:bg-slate-800 dark:hover:bg-slate-700 dark:text-blue-400 focus:outline-none focus:ring-2 focus:ring-accent"
        >
          {isCreating ? <Loader2 className="w-4 h-4 animate-spin" /> : <MessageSquarePlus className="w-4 h-4" />}
          New Analysis
        </button>
      </div>

      {/* Search */}
      <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-700">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search history..."
            className="w-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md py-2 pl-9 pr-3 text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent dark:text-slate-200 placeholder-slate-400"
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
        ) : filteredChats.length === 0 ? (
          <div className="text-center text-sm text-slate-500 mt-4 p-4">
            No chats found.
          </div>
        ) : (
          <>
            {/* Top-Level Draft Display */}
            {activeChatId === null && !searchQuery && (
              <div className="group w-full flex items-center justify-between px-3 py-2.5 rounded-md text-left text-sm transition-colors cursor-pointer relative bg-blue-100 dark:bg-accent/20 text-blue-900 dark:text-blue-100 font-medium">
                <div className="flex items-center gap-3 flex-1 min-w-0">
                  <MessageSquare className="w-4 h-4 flex-shrink-0 text-accent" />
                  <span className="truncate italic">New Analysis</span>
                </div>
              </div>
            )}
            
            {filteredChats.map((chat) => (
              <div
                key={chat.id}
                onClick={() => {
                  if (editingChatId !== chat.id) setActiveChatId(chat.id);
                }}
              className={`group w-full flex items-center justify-between px-3 py-2.5 rounded-md text-left text-sm transition-colors cursor-pointer relative ${
                activeChatId === chat.id
                  ? 'bg-blue-100 dark:bg-accent/20 text-blue-900 dark:text-blue-100 font-medium'
                  : 'text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-800'
              }`}
            >
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <MessageSquare className={`w-4 h-4 flex-shrink-0 ${activeChatId === chat.id ? 'text-accent' : 'text-slate-400'}`} />
                {editingChatId === chat.id ? (
                  <div className="flex items-center gap-1.5 w-full pr-1" onClick={e => e.stopPropagation()}>
                    <input
                      type="text"
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') handleRename();
                        if (e.key === 'Escape') setEditingChatId(null);
                      }}
                      onBlur={() => {
                        if (editTitle.trim() && editTitle.trim() !== (chat.title || 'New Conversation')) {
                          handleRename();
                        } else {
                          setEditingChatId(null);
                        }
                      }}
                      onFocus={(e) => e.target.select()}
                      className="flex-1 bg-white dark:bg-slate-800 border-2 border-accent rounded-md px-1.5 py-0.5 text-sm focus:outline-none w-full text-slate-800 dark:text-slate-200"
                      autoFocus
                    />
                    <button 
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={handleRename}
                      disabled={isRenaming}
                      className="p-1 text-white bg-accent hover:bg-accent-hover rounded-md flex-shrink-0 transition-colors"
                      title="Save"
                    >
                      {isRenaming ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                ) : (
                  <span className="truncate">{chat.title || 'New Conversation'}</span>
                )}
              </div>
              
              <div className="relative">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setOpenDropdownId(openDropdownId === chat.id ? null : chat.id);
                  }}
                  className="p-1 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 transition-colors rounded-md hover:bg-slate-300 dark:hover:bg-slate-700"
                  title="Options"
                >
                  <MoreVertical className="w-4 h-4" />
                </button>
                
                {openDropdownId === chat.id && (
                  <div 
                    ref={dropdownRef}
                    className="absolute right-0 top-full mt-1 w-32 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md shadow-lg z-50 py-1"
                  >
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditTitle(chat.title || 'New Conversation');
                        setEditingChatId(chat.id);
                        setOpenDropdownId(null);
                      }}
                      className="w-full text-left px-4 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-700/50"
                    >
                      Rename
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setChatToDelete(chat.id);
                        setOpenDropdownId(null);
                      }}
                      className="w-full text-left px-4 py-2 text-sm text-red-600 dark:text-red-400 hover:bg-slate-100 dark:hover:bg-slate-700/50 flex items-center gap-2"
                    >
                      <Trash2 className="w-4 h-4" />
                      Delete
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
          </>
        )}
      </div>

      {/* User Profile Footer */}
      <div className="p-4 border-t border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 transition-colors">
        <div className="flex items-center justify-between">
          <div className="flex flex-col overflow-hidden">
            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200 truncate">{user?.full_name}</span>
            <span className="text-xs text-slate-500 dark:text-slate-400 truncate">{user?.email}</span>
            {user?.email === 'swayam.mengle@gmail.com' && (
              <Link to="/admin" className="text-xs text-accent hover:text-accent-hover font-medium mt-1">
                Admin Dashboard
              </Link>
            )}
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setIsSettingsOpen(true)}
              className="p-2 text-slate-400 hover:text-accent hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded-md transition-colors"
              title="Settings"
            >
              <Settings className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {chatToDelete !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-xl w-full max-w-sm overflow-hidden border border-slate-200 dark:border-slate-700 p-6">
            <h3 className="text-lg font-bold text-slate-800 dark:text-white mb-2">Delete this chat?</h3>
            <p className="text-sm text-slate-500 dark:text-slate-300 mb-6">
              This will permanently delete the chat and its messages/documents. This action cannot be undone.
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setChatToDelete(null)}
                disabled={isDeleting}
                className="px-4 py-2 text-sm font-medium text-slate-700 dark:text-slate-200 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                disabled={isDeleting}
                className="px-4 py-2 text-sm font-medium text-white bg-red-500 hover:bg-red-600 rounded-lg transition-colors flex items-center gap-2"
              >
                {isDeleting && <Loader2 className="w-4 h-4 animate-spin" />}
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Settings Modal */}
      <SettingsModal isOpen={isSettingsOpen} onClose={() => setIsSettingsOpen(false)} />
    </div>
  );
};

export default Sidebar;
