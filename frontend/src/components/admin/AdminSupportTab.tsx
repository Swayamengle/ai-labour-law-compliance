import React, { useState, useEffect } from 'react';
import { AdminSupportUser, SupportConversation, getAdminUsers, getAdminUserConversations } from '../../api/support';
import { MessageSquare, ArrowLeft, Inbox } from 'lucide-react';
import { useSupport } from '../../context/SupportContext';
import AdminSupportConversationDetail from './AdminSupportConversationDetail';

interface Props {
  initialUserId?: number | null;
}

export const AdminSupportTab: React.FC<Props> = ({ initialUserId }) => {
  const [users, setUsers] = useState<AdminSupportUser[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(initialUserId || null);
  const [conversations, setConversations] = useState<SupportConversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const { lastEvent } = useSupport();

  useEffect(() => {
    fetchUsers();
  }, []);

  useEffect(() => {
    if (initialUserId) {
      setSelectedUserId(initialUserId);
      fetchUserConversations(initialUserId);
      setActiveConversationId(null);
    }
  }, [initialUserId]);

  useEffect(() => {
    if (lastEvent) {
      if (lastEvent.type === 'support_conversation_created' || lastEvent.type === 'support_message_created' || lastEvent.type === 'support_conversation_deleted' || lastEvent.type === 'support_conversation_closed' || lastEvent.type === 'support_messages_read') {
        fetchUsers();
        if (selectedUserId) {
          if (lastEvent.data.user_id === selectedUserId) {
            fetchUserConversations(selectedUserId);
          }
        }
      }
    }
  }, [lastEvent, selectedUserId]);

  const fetchUsers = async () => {
    try {
      const data = await getAdminUsers();
      setUsers(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const fetchUserConversations = async (userId: number) => {
    try {
      const data = await getAdminUserConversations(userId);
      setConversations(data);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSelectUser = (userId: number) => {
    setSelectedUserId(userId);
    setActiveConversationId(null);
    fetchUserConversations(userId);
  };

  if (loading) {
    return <div className="p-6 text-neutral text-sm font-medium">Loading support data...</div>;
  }

  return (
    <div className="bg-surface border border-border shadow-soft rounded-2xl h-[80vh] flex overflow-hidden animate-fade-up">
      {/* Users List */}
      <div className={`w-full md:w-1/3 border-r border-border flex flex-col ${selectedUserId || activeConversationId ? 'hidden md:flex' : 'flex'}`}>
        <div className="px-5 py-4 border-b border-border bg-canvas">
          <p className="eyebrow text-neutral">Users Needing Attention</p>
        </div>
        <div className="flex-1 overflow-y-auto">
          {users.length === 0 ? (
            <div className="p-8 text-center">
              <div className="w-11 h-11 rounded-full bg-surface-inactive flex items-center justify-center mx-auto mb-3">
                <Inbox className="w-5 h-5 text-neutral" />
              </div>
              <p className="text-secondary text-sm font-medium">No support queries.</p>
            </div>
          ) : (
            users.map(u => (
              <button
                key={u.user_id}
                onClick={() => handleSelectUser(u.user_id)}
                className={`w-full text-left px-5 py-4 border-b border-border transition-colors flex justify-between items-center gap-3 border-l-[3px] ${
                  selectedUserId === u.user_id ? 'bg-accent-light border-l-accent' : 'border-l-transparent hover:bg-canvas'
                }`}
              >
                <div className="min-w-0">
                  <div className={`font-bold text-sm truncate ${selectedUserId === u.user_id ? 'text-accent-ink' : 'text-primary'}`}>{u.full_name || u.email}</div>
                  <div className="text-xs text-secondary truncate mt-0.5">{u.email}</div>
                </div>
                {u.unread_count > 0 && (
                  <span className="bg-red-600 text-white text-xs font-bold px-2 py-0.5 rounded-full shrink-0">
                    {u.unread_count}
                  </span>
                )}
              </button>
            ))
          )}
        </div>
      </div>

      {/* Conversations or Conversation Detail */}
      <div className={`w-full md:w-2/3 flex flex-col ${!selectedUserId && !activeConversationId ? 'hidden md:flex' : 'flex'}`}>
        {!selectedUserId ? (
          <div className="flex-1 flex flex-col items-center justify-center text-secondary p-8 text-center">
            <div className="w-12 h-12 rounded-full bg-surface-inactive flex items-center justify-center mb-3">
              <MessageSquare className="w-6 h-6 text-neutral" />
            </div>
            <p className="text-sm font-medium">Select a user to view their queries.</p>
          </div>
        ) : !activeConversationId ? (
          <div className="flex flex-col h-full">
            <div className="px-5 py-4 border-b border-border bg-canvas flex items-center gap-3">
              <button onClick={() => setSelectedUserId(null)} className="md:hidden text-secondary hover:text-primary p-1 -ml-1" aria-label="Back to users">
                <ArrowLeft className="w-5 h-5" />
              </button>
              <h2 className="font-bold text-primary text-sm tracking-tight">Conversations</h2>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-canvas">
              {conversations.length === 0 ? (
                <div className="text-secondary text-sm font-medium text-center py-10">No conversations found.</div>
              ) : (
                conversations.map(conv => (
                  <button
                    key={conv.id}
                    onClick={() => setActiveConversationId(conv.id)}
                    className="w-full text-left p-4 rounded-2xl border border-border bg-surface shadow-soft hover:shadow-[var(--shadow-lift)] hover:-translate-y-0.5 hover:border-accent/50 transition-all duration-300 flex items-start gap-3"
                  >
                    <div className="p-2 rounded-xl bg-surface-inactive shrink-0">
                      <MessageSquare className="w-5 h-5 text-neutral" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-start mb-1.5 gap-2">
                        <h3 className="font-bold text-primary text-sm truncate pr-2 tracking-tight">{conv.subject}</h3>
                        {conv.unread_count > 0 && (
                          <span className="bg-red-600 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0">
                            {conv.unread_count} unread
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-secondary flex items-center gap-2">
                        <span className={`px-2 py-0.5 rounded-full font-bold text-[10px] uppercase tracking-wide ${conv.status === 'OPEN' ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300' : 'bg-surface-inactive text-neutral'}`}>
                          {conv.status}
                        </span>
                        <span>{new Date(conv.last_message_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        ) : (
          <AdminSupportConversationDetail 
            conversationId={activeConversationId}
            onBack={() => {
              setActiveConversationId(null);
              fetchUserConversations(selectedUserId);
              fetchUsers();
            }}
          />
        )}
      </div>
    </div>
  );
};
