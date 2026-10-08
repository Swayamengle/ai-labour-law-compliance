import React, { useState, useEffect, useRef } from 'react';
import { SupportConversationDetail as ConversationDetail, getConversation, createConversation, sendUserMessage, markUserConversationRead } from '../../api/support';
import { ArrowLeft, Send } from 'lucide-react';
import { useSupport } from '../../context/SupportContext';
import { useTranslation } from '../../hooks/useTranslation';

interface Props {
  conversationId: number | null;
  isNew: boolean;
  onBack: () => void;
  onConversationCreated: (id: number) => void;
}

const SupportConversationDetail: React.FC<Props> = ({ conversationId, isNew, onBack, onConversationCreated }) => {
  const [detail, setDetail] = useState<ConversationDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { lastEvent } = useSupport();
  const { t } = useTranslation();

  useEffect(() => {
    if (conversationId) {
      loadConversation();
    }
  }, [conversationId]);

  useEffect(() => {
    if (lastEvent && conversationId) {
      if (
        (lastEvent.type === 'support_message_created' || lastEvent.type === 'support_conversation_closed') && 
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
    if (!conversationId) return;
    setLoading(true);
    try {
      const data = await getConversation(conversationId);
      setDetail(data);
      if (data.messages.some(m => m.sender_role === 'ADMIN' && !m.read_at)) {
        await markUserConversationRead(conversationId);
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
      if (isNew) {
        if (!subject.trim()) return;
        const newConv = await createConversation(subject, message);
        onConversationCreated(newConv.id);
      } else if (conversationId) {
        await sendUserMessage(conversationId, message);
        setMessage('');
        loadConversation();
      }
    } catch (err) {
      console.error("Failed to send", err);
    } finally {
      setSending(false);
    }
  };

  if (isNew) {
    return (
      <div className="flex flex-col h-full bg-surface">
        <div className="px-5 py-4 border-b border-border bg-canvas">
          <button onClick={onBack} className="flex items-center text-sm font-medium text-secondary hover:text-accent mb-3 w-fit transition-colors">
            <ArrowLeft className="w-4 h-4 mr-1.5" />
            {t('support.backToQueries', 'Back to Queries')}
          </button>
          <h2 className="text-lg font-bold text-primary tracking-tight">{t('support.newQuery', 'New Support Query')}</h2>
        </div>
        <form onSubmit={handleSend} className="p-6 flex-1 flex flex-col gap-5 overflow-y-auto max-w-2xl w-full mx-auto">
          <div>
            <label className="block text-sm font-semibold text-secondary mb-2">{t('support.subject', 'Subject')}</label>
            <input 
              type="text" 
              value={subject}
              onChange={e => setSubject(e.target.value)}
              className="input p-3 text-sm"
              placeholder={t('support.subjectPlaceholder', 'What is your question about?')}
              required
            />
          </div>
          <div className="flex-1 flex flex-col">
            <label className="block text-sm font-semibold text-secondary mb-2">{t('support.message', 'Message')}</label>
            <textarea 
              value={message}
              onChange={e => setMessage(e.target.value)}
              className="input flex-1 p-3 text-sm resize-none min-h-[200px]"
              placeholder={t('support.messagePlaceholder', 'Describe your employment-related question...')}
              required
            />
          </div>
          <button 
            type="submit"
            disabled={sending || !subject.trim() || !message.trim()}
            className="btn-primary w-full py-3"
          >
            {sending ? '...' : t('support.startConversation', 'Start Conversation')}
          </button>
        </form>
      </div>
    );
  }

  if (loading && (!detail || detail.id !== conversationId)) {
    return <div className="flex-1 flex items-center justify-center text-neutral text-sm font-medium">Loading...</div>;
  }

  if (!detail) {
    return null;
  }

  return (
    <div className="flex flex-col h-full bg-surface">
      <div className="px-5 py-4 border-b border-border bg-canvas">
        <button onClick={onBack} className="flex items-center text-sm font-medium text-secondary hover:text-accent mb-3 w-fit transition-colors">
          <ArrowLeft className="w-4 h-4 mr-1.5" />
          {t('support.backToQueries', 'Back to Queries')}
        </button>
        <div className="flex items-center justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-lg font-bold text-primary truncate tracking-tight">{detail.subject}</h2>
            <span className={`inline-block mt-1.5 text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wide ${detail.status === 'OPEN' ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300' : 'bg-surface-inactive text-neutral'}`}>
              {detail.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
            </span>
          </div>
        </div>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4 bg-canvas">
        {detail.messages.map(msg => {
          const isUser = msg.sender_role === 'USER';
          return (
            <div key={msg.id} className={`flex flex-col ${isUser ? 'items-end' : 'items-start'} animate-fade-up`}>
              <span className="text-[10px] text-neutral mb-1.5 px-1 font-bold uppercase tracking-wide">
                {isUser ? t('support.you', 'You') : t('support.lexJurisSupport', 'LexJuris Support')}
              </span>
              <div className={`max-w-[85%] p-3.5 shadow-soft ${
                isUser ? 'bg-primary text-surface rounded-2xl rounded-br-md' : 'bg-surface border border-border text-primary rounded-2xl rounded-bl-md'
              }`}>
                <div className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</div>
                <div className={`text-[10px] mt-2 text-right font-medium ${isUser ? 'opacity-70' : 'text-neutral'}`}>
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
            {t('support.conversationClosed', 'This conversation has been closed.')}
          </div>
        ) : (
          <form onSubmit={handleSend} className="flex gap-2">
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder={t('support.typeMessage', 'Type your message...')}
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

export default SupportConversationDetail;
