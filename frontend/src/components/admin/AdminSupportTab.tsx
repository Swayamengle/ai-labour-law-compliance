import React, { useState, useEffect } from 'react';
import { AdminSupportUser, SupportConversation, getAdminUsers, getAdminUserConversations } from '../../api/support';
import { MessageSquare } from 'lucide-react';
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
    return <div className="p-6 text-neutral">Loading support data...</div>;
  }

  return (
    <div className="bg-surface border border-border shadow-sm rounded-sm h-[80vh] flex overflow-hidden">
      {/* Users List */}
      <div className={`w-full md:w-1/3 border-r border-border flex flex-col ${selectedUserId || activeConversationId ? 'hidden md:flex' : 'flex'}`}>
        <div className="p-4 border-b border-border bg-canvas font-bold text-primary">
          Users Needing Attention
        </div>
        <div className="flex-1 overflow-y-auto">
          {users.length === 0 ? (
            <div className="p-4 text-secondary text-sm">No support queries.</div>
          ) : (
            users.map(u => (
              <button
                key={u.user_id}
                onClick={() => handleSelectUser(u.user_id)}
                className={`w-full text-left p-4 border-b border-border transition-colors flex justify-between items-center ${
                  selectedUserId === u.user_id ? 'bg-surface-inactive border-l-4 border-l-primary' : 'hover:bg-canvas'
                }`}
              >
                <div>
                  <div className="font-bold text-primary text-sm">{u.full_name || u.email}</div>
                  <div className="text-xs text-secondary">{u.email}</div>
                </div>
                {u.unread_count > 0 && (
                  <span className="bg-red-500 text-white text-xs font-bold px-2 py-0.5 rounded-full shrink-0">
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
          <div className="flex-1 flex items-center justify-center text-secondary">
            Select a user to view their queries.
          </div>
        ) : !activeConversationId ? (
          <div className="flex flex-col h-full">
            <div className="p-4 border-b border-border bg-canvas flex items-center gap-3">
              <button onClick={() => setSelectedUserId(null)} className="md:hidden text-secondary hover:text-primary">
                ← Back
              </button>
              <h2 className="font-bold text-primary text-sm">Conversations</h2>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-2 bg-canvas">
              {conversations.length === 0 ? (
                <div className="text-secondary text-sm">No conversations found.</div>
              ) : (
                conversations.map(conv => (
                  <button
                    key={conv.id}
                    onClick={() => setActiveConversationId(conv.id)}
                    className="w-full text-left p-4 rounded-sm border border-border bg-surface hover:border-primary transition-colors flex items-start gap-3"
                  >
                    <MessageSquare className="w-5 h-5 text-secondary mt-0.5" />
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between items-start mb-1">
                        <h3 className="font-bold text-primary text-sm truncate pr-2">{conv.subject}</h3>
                        {conv.unread_count > 0 && (
                          <span className="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0">
                            {conv.unread_count} unread
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-secondary flex items-center gap-2">
                        <span className={`px-1.5 py-0.5 rounded-sm font-bold ${conv.status === 'OPEN' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' : 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400'}`}>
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
