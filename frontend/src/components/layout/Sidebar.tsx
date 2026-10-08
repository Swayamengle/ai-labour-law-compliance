import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { useChat } from '../../context/ChatContext';
import { useAuth } from '../../context/AuthContext';
import { MessageSquarePlus, MessageSquare, Search, Loader2, Settings, MoreVertical, Trash2, Check, ChevronLeft, ChevronRight, Scale, ShieldCheck } from 'lucide-react';
import SettingsModal from '../settings/SettingsModal';
import { useTranslation } from '../../hooks/useTranslation';

const Sidebar: React.FC = () => {
  const {
    chats,
    activeChatId,
    isLoadingChats,
    setActiveChatId,
    deleteChat,
    renameChat,
    createNewChat,
    activeChatMessages,
    activeChatDocuments,
    newAnalysisToastVisible
  } = useChat();

  const isChatEmpty = (chat: any) => {
    if (chat.id === activeChatId) {
      return activeChatMessages.length === 0 && activeChatDocuments.length === 0;
    }
    return !chat.last_message_at && (!chat.title || chat.title === 'New Analysis');
  };

  const { user } = useAuth();
  const { t } = useTranslation();
  const [isCreating, setIsCreating] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const [openDropdownId, setOpenDropdownId] = useState<number | null>(null);
  const [chatToDelete, setChatToDelete] = useState<number | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const [editingChatId, setEditingChatId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [isRenaming, setIsRenaming] = useState(false);

  const [isCollapsed, setIsCollapsed] = useState(() => {
    return localStorage.getItem('sidebar_collapsed') === 'true';
  });

  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    localStorage.setItem('sidebar_collapsed', isCollapsed.toString());
  }, [isCollapsed]);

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
    if (isCollapsed) setIsCollapsed(false);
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
    <>
      {/* Mobile Backdrop */}
      {!isCollapsed && (
        <div 
          className="sm:hidden fixed inset-0 bg-black/60 z-40 transition-opacity duration-300"
          onClick={() => setIsCollapsed(true)}
        />
      )}

      <div className={`relative ${isCollapsed ? 'w-0 sm:w-16 max-sm:-translate-x-full' : 'w-64 max-sm:translate-x-0'} flex-shrink-0 border-r border-border bg-surface flex flex-col h-full transition-all duration-300 z-20 max-sm:fixed max-sm:inset-y-0 max-sm:left-0 max-sm:z-50 max-sm:w-[100vw] max-sm:h-[100dvh]`}>
      {/* Collapse Toggle Button */}
      <button
        onClick={() => setIsCollapsed(!isCollapsed)}
        className={`absolute right-0 top-1/2 -translate-y-1/2 ${isCollapsed ? 'translate-x-full sm:translate-x-1/2' : 'translate-x-1/2 max-sm:-translate-x-6'} w-10 h-10 sm:w-7 sm:h-7 bg-[#1E293B] border border-[#334155] rounded-full flex items-center justify-center shadow-md z-50 text-[#14B8A6] hover:bg-[#0F172A] hover:text-[#2DD4BF] hover:scale-110 transition-all focus:outline-none focus:ring-2 focus:ring-[#14B8A6]`}
        title={isCollapsed ? "Open Sidebar" : "Close Sidebar"}
      >
        {isCollapsed ? <ChevronRight className="w-5 h-5 sm:w-4 sm:h-4" /> : <ChevronLeft className="w-5 h-5 sm:w-4 sm:h-4" />}
      </button>

      <div className={`flex flex-col h-full w-64 max-sm:w-full ${isCollapsed ? 'opacity-0 sm:opacity-100 sm:w-16 pointer-events-none sm:pointer-events-auto overflow-hidden max-sm:opacity-100 max-sm:pointer-events-auto' : 'opacity-100'} transition-all duration-300`}>
        {/* Toast Notification for Bug 4 */}
        {newAnalysisToastVisible && !isCollapsed && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 bg-primary text-surface text-xs font-medium px-3.5 py-1.5 rounded-full shadow-[var(--shadow-lift)] z-50 animate-fade-up pointer-events-none whitespace-nowrap">
            Already in a new analysis.
          </div>
        )}

        {/* Header & New Chat */}
        <div className={`p-4 border-b border-border ${isCollapsed ? 'sm:px-2 sm:flex sm:flex-col sm:items-center' : ''}`}>
          <div className={`flex items-center gap-2 text-primary font-bold text-xl mb-4 ${isCollapsed ? 'sm:justify-center' : ''}`}>
            <div className="bg-primary text-surface p-1.5 rounded-lg flex-shrink-0">
              <Scale className="w-4 h-4" />
            </div>
            {!isCollapsed && <span className="tracking-tight">LexJuris</span>}
          </div>
          <button
            onClick={handleNewChat}
            disabled={isCreating}
            title={isCollapsed ? t("chat.newChat") : undefined}
            className={`flex items-center justify-center gap-2 bg-accent hover:bg-accent-hover text-white shadow-[0_8px_20px_-8px_rgb(15_118_110/0.55)] hover:-translate-y-px transition-all ${isCollapsed ? 'w-11 h-11 rounded-full' : 'px-4 py-2.5 w-full rounded-xl'} font-semibold disabled:opacity-50`}
          >
            {isCreating ? <Loader2 className="w-4 h-4 animate-spin" /> : <MessageSquarePlus className="w-4 h-4" />}
            {!isCollapsed && <span>{t("chat.newChat")}</span>}
          </button>
        </div>

        {/* Search */}
        {!isCollapsed && (
          <div className="px-4 py-3 border-b border-border">
            <div className="relative">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-neutral" />
              <input
                type="search"
                autoComplete="off"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t("chat.search")}
                className="input py-2 pl-9 pr-3 text-sm"
              />
            </div>
          </div>
        )}

        {/* Chat List */}
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {isLoadingChats ? (
            <div className="flex justify-center p-4">
              <Loader2 className="w-5 h-5 animate-spin text-neutral" />
            </div>
          ) : chats.length === 0 ? (
            !isCollapsed && <div className="text-center text-sm text-neutral mt-4 p-4 font-medium">
              No previous chats. Start a new analysis.
            </div>
          ) : filteredChats.length === 0 ? (
            !isCollapsed && <div className="text-center text-sm text-neutral mt-4 p-4 font-medium">
              No chats found.
            </div>
          ) : (
            <>
              {filteredChats.map((chat) => (
                <div
                  key={chat.id}
                  onClick={() => {
                    if (editingChatId !== chat.id) setActiveChatId(chat.id);
                  }}
                  title={isCollapsed ? (chat.title || 'New Conversation') : undefined}
                  className={`group w-full flex items-center ${isCollapsed ? 'justify-center p-2 mx-auto w-10 h-10' : 'justify-between px-3 py-2.5'} rounded-xl text-left text-sm transition-all cursor-pointer relative ${activeChatId === chat.id
                    ? 'bg-accent-light border border-accent/25 text-primary font-semibold shadow-[var(--shadow-soft)]'
                    : 'text-secondary hover:bg-surface-inactive border border-transparent'
                    }`}
                >
                  <div className={`flex items-center gap-3 flex-1 min-w-0 ${isCollapsed ? 'justify-center' : ''}`}>
                    <MessageSquare className={`w-4 h-4 flex-shrink-0 ${activeChatId === chat.id ? 'text-primary' : 'text-neutral'}`} />
                    {!isCollapsed && (
                      editingChatId === chat.id ? (
                        <div className="flex items-center gap-1.5 w-full pr-1" onClick={e => e.stopPropagation()}>
                          <input
                            type="text"
                            autoComplete="off"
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
                            className="flex-1 bg-surface border border-accent rounded-lg px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-accent/25 w-full text-primary"
                            autoFocus
                          />
                          <button
                            onMouseDown={(e) => e.preventDefault()}
                            onClick={handleRename}
                            disabled={isRenaming}
                            className="p-1.5 text-white bg-accent hover:bg-accent-hover rounded-lg flex-shrink-0 transition-colors"
                            title="Save"
                          >
                            {isRenaming ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                          </button>
                        </div>
                      ) : (
                        <span className="truncate font-medium">{chat.title || 'New Conversation'}</span>
                      )
                    )}
                  </div>

                  {!isCollapsed && (
                    <div className="relative">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenDropdownId(openDropdownId === chat.id ? null : chat.id);
                        }}
                        className="p-1.5 text-neutral hover:text-primary transition-colors rounded-lg hover:bg-surface-inactive opacity-0 group-hover:opacity-100 focus:opacity-100 max-sm:opacity-100"
                        title="Options"
                      >
                        <MoreVertical className="w-4 h-4" />
                      </button>

                      {openDropdownId === chat.id && (
                        <div
                          ref={dropdownRef}
                          className="absolute right-0 top-full mt-1.5 w-36 bg-surface border border-border rounded-xl shadow-[var(--shadow-lift)] z-50 py-1.5"
                        >
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditTitle(chat.title || 'New Conversation');
                              setEditingChatId(chat.id);
                              setOpenDropdownId(null);
                            }}
                            className="w-full text-left px-4 py-2 text-sm text-primary hover:bg-canvas font-medium"
                          >
                            {t("chat.rename")}
                          </button>
                          {!isChatEmpty(chat) && (
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setChatToDelete(chat.id);
                                setOpenDropdownId(null);
                              }}
                              className="w-full text-left px-4 py-2 text-sm text-[#B91C1C] hover:bg-[#FEF2F2] flex items-center gap-2 font-medium"
                            >
                              <Trash2 className="w-4 h-4" />
                              {t("chat.delete")}
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </>
          )}
        </div>

        {/* User Profile Footer */}
        <div className={`p-4 border-t border-border bg-surface transition-colors ${isCollapsed ? 'flex justify-center items-center' : ''}`}>
          <div className={`flex ${isCollapsed ? 'flex-col gap-4' : 'items-center justify-between'} w-full`}>
            {!isCollapsed && (
              <div className="flex flex-col overflow-hidden">
                <span className="text-sm font-bold text-primary truncate">{user?.username || "Username not set"}</span>
                {user?.role === 'admin' && (
                  <Link to="/admin" className="text-xs text-secondary hover:text-primary font-semibold mt-1 transition-colors">
                    {t("admin.dashboard")}
                  </Link>
                )}
              </div>
            )}
            <div className="flex items-center gap-1">
              <button
                onClick={() => setIsSettingsOpen(true)}
                className="p-2 text-neutral hover:text-primary hover:bg-surface-inactive rounded-xl transition-colors"
                title="Settings"
              >
                <Settings className="w-4 h-4" />
              </button>
            </div>
            {isCollapsed && user?.role === 'admin' && (
              <Link to="/admin" title="Admin Dashboard" className="p-2 text-neutral hover:text-primary hover:bg-surface-inactive rounded-xl transition-colors">
                <ShieldCheck className="w-4 h-4" />
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {chatToDelete !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#12171F]/40 backdrop-blur-sm">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-sm overflow-hidden border border-border p-6 animate-fade-up">
            <h3 className="text-lg font-semibold text-primary mb-2 tracking-tight">Delete this chat?</h3>
            <p className="text-sm text-secondary mb-6 leading-relaxed">
              This will permanently delete the chat and its messages/documents. This action cannot be undone.
            </p>
            <div className="flex justify-end gap-2.5">
              <button
                onClick={() => setChatToDelete(null)}
                disabled={isDeleting}
                className="btn-secondary px-4 py-2 text-sm"
              >
                {t("settings.cancel")}
              </button>
              <button
                onClick={confirmDelete}
                disabled={isDeleting}
                className="px-4 py-2 text-sm font-semibold text-white bg-[#DC2626] hover:bg-[#B91C1B] rounded-xl transition-all hover:-translate-y-px flex items-center gap-2 disabled:opacity-50 shadow-[0_8px_20px_-8px_rgb(220_38_38/0.5)]"
              >
                {isDeleting && <Loader2 className="w-4 h-4 animate-spin" />}
                {t("chat.delete")}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Settings Modal */}
      <SettingsModal isOpen={isSettingsOpen} onClose={() => setIsSettingsOpen(false)} />
      </div>
    </>
  );
};

export default Sidebar;
