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
      <div className="flex flex-col h-full bg-[#0F172A]">
        <div className="p-4 border-b border-[#334155] bg-[#1E293B] flex flex-col">
          <button onClick={onBack} className="flex items-center text-sm text-[#94A3B8] hover:text-accent mb-3 w-fit">
            <ArrowLeft className="w-4 h-4 mr-1" />
            {t('support.backToQueries', 'Back to Queries')}
          </button>
          <h2 className="text-lg font-bold text-white">{t('support.newQuery', 'New Support Query')}</h2>
        </div>
        <form onSubmit={handleSend} className="p-6 flex-1 flex flex-col gap-6 overflow-y-auto">
          <div>
            <label className="block text-sm font-bold text-[#94A3B8] mb-2">{t('support.subject', 'Subject')}</label>
            <input 
              type="text" 
              value={subject}
              onChange={e => setSubject(e.target.value)}
              className="w-full bg-[#1E293B] border border-[#334155] rounded-md p-3 text-white focus:outline-none focus:border-accent"
              placeholder={t('support.subjectPlaceholder', 'What is your question about?')}
              required
            />
          </div>
          <div className="flex-1 flex flex-col">
            <label className="block text-sm font-bold text-[#94A3B8] mb-2">{t('support.message', 'Message')}</label>
            <textarea 
              value={message}
              onChange={e => setMessage(e.target.value)}
              className="w-full flex-1 bg-[#1E293B] border border-[#334155] rounded-md p-3 text-white focus:outline-none focus:border-accent resize-none min-h-[200px]"
              placeholder={t('support.messagePlaceholder', 'Describe your employment-related question...')}
              required
            />
          </div>
          <button 
            type="submit"
            disabled={sending || !subject.trim() || !message.trim()}
            className="w-full bg-accent hover:bg-teal-400 text-[#0F172A] font-bold py-3 px-4 rounded-md transition-colors disabled:opacity-50"
          >
            {sending ? '...' : t('support.startConversation', 'Start Conversation')}
          </button>
        </form>
      </div>
    );
  }

  if (loading && (!detail || detail.id !== conversationId)) {
    return <div className="flex-1 flex items-center justify-center text-[#94A3B8]">Loading...</div>;
  }

  if (!detail) {
    return null;
  }

  return (
    <div className="flex flex-col h-full bg-[#0F172A]">
      <div className="p-4 border-b border-[#334155] bg-[#1E293B] flex flex-col">
        <button onClick={onBack} className="flex items-center text-sm text-[#94A3B8] hover:text-accent mb-3 w-fit">
          <ArrowLeft className="w-4 h-4 mr-1" />
          {t('support.backToQueries', 'Back to Queries')}
        </button>
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <div>
              <h2 className="text-lg font-bold text-white truncate max-w-md">{detail.subject}</h2>
              <span className={`text-xs font-bold px-2 py-0.5 rounded-sm ${detail.status === 'OPEN' ? 'bg-green-900/30 text-green-400' : 'bg-gray-800 text-gray-400'}`}>
                {detail.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
              </span>
            </div>
          </div>
        </div>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {detail.messages.map(msg => {
          const isUser = msg.sender_role === 'USER';
          return (
            <div key={msg.id} className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
              <span className="text-xs text-[#94A3B8] mb-1 px-1">
                {isUser ? t('support.you', 'You') : t('support.lexJurisSupport', 'LexJuris Support')}
              </span>
              <div className={`max-w-[85%] rounded-md p-3 ${
                isUser ? 'bg-accent text-[#0F172A]' : 'bg-[#1E293B] border border-[#334155] text-white'
              }`}>
                <div className="whitespace-pre-wrap text-sm">{msg.content}</div>
                <div className={`text-[10px] mt-2 text-right ${isUser ? 'text-teal-900/70' : 'text-[#64748B]'}`}>
                  {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>
            </div>
          );
        })}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="p-4 border-t border-[#334155] bg-[#1E293B]">
        {detail.status === 'CLOSED' ? (
          <div className="text-center text-[#94A3B8] py-2 text-sm">
            {t('support.conversationClosed', 'This conversation has been closed.')}
          </div>
        ) : (
          <form onSubmit={handleSend} className="flex gap-2">
            <textarea
              value={message}
              onChange={e => setMessage(e.target.value)}
              placeholder={t('support.typeMessage', 'Type your message...')}
              className="flex-1 bg-[#0F172A] border border-[#334155] rounded-md p-3 text-white text-sm focus:outline-none focus:border-accent resize-none max-h-32 min-h-[44px]"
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
              className="bg-accent hover:bg-teal-400 text-[#0F172A] p-3 rounded-md transition-colors disabled:opacity-50 self-end"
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
