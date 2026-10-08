import React, { useState, useEffect, useRef } from 'react';
import { SupportConversationDetail as ConversationDetail, getAdminConversation, sendAdminMessage, markAdminConversationRead, closeConversation } from '../../api/support';
import { ArrowLeft, Send, MoreVertical } from 'lucide-react';
import { useSupport } from '../../context/SupportContext';
import { useTranslation } from '../../hooks/useTranslation';

interface Props {
  conversationId: number;
  onBack: () => void;
}

const AdminSupportConversationDetail: React.FC<Props> = ({ conversationId, onBack }) => {
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { lastEvent } = useSupport();

  useEffect(() => {
    loadConversation();
  }, [conversationId]);

  useEffect(() => {
    if (lastEvent && conversationId) {
      if (
        lastEvent.type === 'support_message_created' && 
        lastEvent.data.conversation_id === conversationId
      ) {
        loadConversation();
      }
    }
  }, [lastEvent, conversationId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [detail]);

  const loadConversation = async () => {
    setLoading(true);
    try {
      const data = await getAdminConversation(conversationId);
      setDetail(data);
      if (data.messages.some(m => m.sender_role === 'USER' && !m.read_at)) {
        await markAdminConversationRead(conversationId);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;
    
    setSending(true);
    try {
      await sendAdminMessage(conversationId, message);
      setMessage('');
      loadConversation();
    } catch (err) {
      console.error("Failed to send", err);
    } finally {
      setSending(false);
    }
  };

  const handleClose = async () => {
    if (!confirm('Are you sure you want to close this conversation?')) return;
    try {
      await closeConversation(conversationId);
      loadConversation();
    } catch (err) {
      console.error(err);
    }
  };

  const [showMenu, setShowMenu] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const { t } = useTranslation();

  const handleDelete = async () => {
    setIsDeleting(true);
    try {
      await import('../../api/support').then(m => m.deleteConversation(conversationId));
      onBack();
    } catch (err) {
      console.error(err);
      setIsDeleting(false);
      setShowDeleteModal(false);
    }
  };

  if (loading && (!detail || detail.id !== conversationId)) {
    return <div className="flex-1 flex items-center justify-center text-secondary">Loading...</div>;
  }

  if (!detail) {
    return null;
  }

  return (
    <div className="flex flex-col h-full bg-surface relative">
      <div className="p-4 border-b border-border bg-canvas flex flex-col">
        <button onClick={onBack} className="flex items-center text-sm text-secondary hover:text-primary mb-3 w-fit">
          <ArrowLeft className="w-4 h-4 mr-1" />
          {t('support.backToConversations', 'Back to Conversations')}
        </button>
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <div>
              <h2 className="text-sm font-bold text-primary truncate max-w-sm">{detail.subject}</h2>
              <div className="flex items-center gap-2 mt-1">
                <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-sm ${detail.status === 'OPEN' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' : 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400'}`}>
                  {detail.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
                </span>
                <span className="text-xs text-secondary">ID: {detail.id}</span>
              </div>
            </div>
          </div>
        </div>
        
        <div className="relative">
          <button 
            onClick={() => setShowMenu(!showMenu)}
            className="p-1.5 rounded-sm hover:bg-surface-inactive text-secondary hover:text-primary transition-colors"
          >
            <MoreVertical className="w-5 h-5" />
          </button>
          
          {showMenu && (
            <div className="absolute right-0 mt-1 w-48 bg-surface border border-border rounded-sm shadow-lg z-20 py-1">
              {detail.status === 'OPEN' && (
                <button
                  onClick={() => { setShowMenu(false); handleClose(); }}
                  className="w-full text-left px-4 py-2 text-sm text-primary hover:bg-surface-inactive transition-colors"
                >
                  {t('support.closeConversation', 'Close Conversation')}
                </button>
              )}
              <button
                onClick={() => { setShowMenu(false); setShowDeleteModal(true); }}
                className="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 dark:hover:bg-red-900/30 transition-colors"
              >
                {t('support.deleteConversation', 'Delete Conversation')}
              </button>
            </div>
          )}
        </div>
      </div>
      
      {showDeleteModal && (
        <div className="absolute inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-surface rounded-sm shadow-xl w-full max-w-md border border-border overflow-hidden">
            <div className="p-6">
              <h3 className="text-lg font-bold text-primary mb-2">{t('support.deleteConfirmTitle', 'Delete this support conversation?')}</h3>
              <p className="text-sm text-secondary mb-6">
                {t('support.deleteConfirmDesc', 'This will permanently delete the conversation and all of its messages. This action cannot be undone.')}
              </p>
              <div className="flex justify-end gap-3">
                <button
                  onClick={() => setShowDeleteModal(false)}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-bold text-secondary hover:bg-canvas border border-transparent rounded-sm transition-colors disabled:opacity-50"
                >
                  {t('settings.cancel', 'Cancel')}
                </button>
                <button
                  onClick={handleDelete}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-bold text-white bg-[#DC2626] hover:bg-[#B91C1C] rounded-sm shadow-sm transition-colors disabled:opacity-50"
                >
                  {isDeleting ? '...' : t('admin.delete', 'Delete')}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-canvas">
        {detail.messages.map(msg => {
          const isAdmin = msg.sender_role === 'ADMIN';
          return (
            <div key={msg.id} className={`flex flex-col ${isAdmin ? 'items-end' : 'items-start'}`}>
              <span className="text-[10px] text-secondary mb-1 px-1 font-bold">
                {isAdmin ? 'You (Admin)' : 'User'}
              </span>
              <div className={`max-w-[85%] rounded-md p-3 ${
                isAdmin ? 'bg-primary text-surface border border-primary' : 'bg-surface border border-border text-primary'
              }`}>
                <div className="whitespace-pre-wrap text-sm">{msg.content}</div>
                <div className={`text-[10px] mt-2 text-right opacity-70`}>
                  {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>
            </div>
          );
        })}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="p-4 border-t border-border bg-surface">
        {detail.status === 'CLOSED' ? (
          <div className="text-center text-secondary py-2 text-sm">
            This conversation is closed.
          </div>
        ) : (
          <form onSubmit={handleSend} className="flex gap-2">
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder="Type your response..."
              className="flex-1 bg-canvas border border-border rounded-sm p-3 text-primary text-sm focus:outline-none focus:border-primary resize-none max-h-32 min-h-[44px]"
              rows={1}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend(e);
                }
              }}
            />
            <button 
              type="submit"
              disabled={sending || !message.trim()}
              className="bg-primary hover:opacity-90 text-surface p-3 rounded-sm transition-opacity disabled:opacity-50 self-end"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
        )}
      </div>
    </div>
  );
};

export default AdminSupportConversationDetail;
