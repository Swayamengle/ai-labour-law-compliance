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
    return <div className="flex-1 flex items-center justify-center text-neutral text-sm font-medium">Loading...</div>;
  }

  if (!detail) {
    return null;
  }

  return (
    <div className="flex flex-col h-full bg-surface relative">
      <div className="px-5 py-4 border-b border-border bg-canvas">
        <button onClick={onBack} className="flex items-center text-sm font-medium text-secondary hover:text-accent mb-3 w-fit transition-colors">
          <ArrowLeft className="w-4 h-4 mr-1.5" />
          {t('support.backToConversations', 'Back to Conversations')}
        </button>
        <div className="flex items-center justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-[15px] font-bold text-primary truncate tracking-tight">{detail.subject}</h2>
            <div className="flex items-center gap-2 mt-1.5">
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wide ${detail.status === 'OPEN' ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300' : 'bg-surface-inactive text-neutral'}`}>
                {detail.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
              </span>
              <span className="text-xs text-neutral font-medium">ID: {detail.id}</span>
            </div>
          </div>
          <div className="relative shrink-0">
            <button 
              onClick={() => setShowMenu(!showMenu)}
              className="p-2 rounded-xl hover:bg-surface-inactive text-secondary hover:text-primary transition-colors"
              aria-label="Conversation options"
            >
              <MoreVertical className="w-5 h-5" />
            </button>
            
            {showMenu && (
              <div className="absolute right-0 mt-1.5 w-52 bg-surface border border-border rounded-xl shadow-[var(--shadow-lift)] z-20 p-1.5">
                {detail.status === 'OPEN' && (
                  <button
                    onClick={() => { setShowMenu(false); handleClose(); }}
                    className="w-full text-left px-3.5 py-2 text-sm font-medium text-primary hover:bg-surface-inactive rounded-lg transition-colors"
                  >
                    {t('support.closeConversation', 'Close Conversation')}
                  </button>
                )}
                <button
                  onClick={() => { setShowMenu(false); setShowDeleteModal(true); }}
                  className="w-full text-left px-3.5 py-2 text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 rounded-lg transition-colors"
                >
                  {t('support.deleteConversation', 'Delete Conversation')}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
      
      {showDeleteModal && (
        <div className="absolute inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-md">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md border border-border overflow-hidden animate-fade-up">
            <div className="p-6">
              <h3 className="text-lg font-bold text-primary mb-2 tracking-tight">{t('support.deleteConfirmTitle', 'Delete this support conversation?')}</h3>
              <p className="text-sm text-secondary mb-6 leading-relaxed">
                {t('support.deleteConfirmDesc', 'This will permanently delete the conversation and all of its messages. This action cannot be undone.')}
              </p>
              <div className="flex justify-end gap-3">
                <button
                  onClick={() => setShowDeleteModal(false)}
                  disabled={isDeleting}
                  className="btn-secondary px-4 py-2 text-sm disabled:opacity-50"
                >
                  {t('settings.cancel', 'Cancel')}
                </button>
                <button
                  onClick={handleDelete}
                  disabled={isDeleting}
                  className="px-4 py-2 text-sm font-bold text-white bg-red-600 hover:bg-red-700 rounded-xl shadow-sm transition-colors disabled:opacity-50"
                >
                  {isDeleting ? '...' : t('admin.delete', 'Delete')}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      
      <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4 bg-canvas">
        {detail.messages.map(msg => {
          const isAdmin = msg.sender_role === 'ADMIN';
          return (
            <div key={msg.id} className={`flex flex-col ${isAdmin ? 'items-end' : 'items-start'} animate-fade-up`}>
              <span className="text-[10px] text-neutral mb-1.5 px-1 font-bold uppercase tracking-wide">
                {isAdmin ? 'You (Admin)' : 'User'}
              </span>
              <div className={`max-w-[85%] p-3.5 shadow-soft ${
                isAdmin ? 'bg-primary text-surface rounded-2xl rounded-br-md' : 'bg-surface border border-border text-primary rounded-2xl rounded-bl-md'
              }`}>
                <div className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</div>
                <div className={`text-[10px] mt-2 text-right opacity-70 font-medium`}>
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
          <div className="text-center text-secondary py-2 text-sm font-medium">
            This conversation is closed.
          </div>
        ) : (
          <form onSubmit={handleSend} className="flex gap-2">
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder="Type your response..."
              className="input flex-1 p-3 text-sm resize-none max-h-32 min-h-[44px]"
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
              className="btn-primary p-3 self-end"
              aria-label="Send message"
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
