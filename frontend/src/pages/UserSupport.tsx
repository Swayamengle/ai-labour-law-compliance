import React, { useState, useEffect } from 'react';
import { SupportConversation } from '../api/support';
import SupportConversationList from '../components/support/SupportConversationList';
import SupportConversationDetail from '../components/support/SupportConversationDetail';
import { getUserConversations } from '../api/support';
import { ArrowLeft, Plus, MessageSquare } from 'lucide-react';
import { useSupport } from '../context/SupportContext';
import { useTranslation } from '../hooks/useTranslation';
import { useNavigate } from 'react-router-dom';

const UserSupport: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [conversations, setConversations] = useState<SupportConversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<number | null>(null);
  const [isCreatingNew, setIsCreatingNew] = useState(false);
  const { lastEvent } = useSupport();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchConversations();
  }, []);

  useEffect(() => {
    if (lastEvent) {
      if (lastEvent.type === 'support_message_created' || lastEvent.type === 'support_conversation_closed' || lastEvent.type === 'support_messages_read') {
        fetchConversations();
      }
    }
  }, [lastEvent]);

  const fetchConversations = async () => {
    try {
      const data = await getUserConversations();
      setConversations(data);
    } catch (err) {
      console.error('Failed to load conversations', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectConversation = (id: number) => {
    setActiveConversationId(id);
    setIsCreatingNew(false);
  };

  const handleNewQuery = () => {
    setActiveConversationId(null);
    setIsCreatingNew(true);
  };

  const handleBack = () => {
    setActiveConversationId(null);
    setIsCreatingNew(false);
  };

  return (
    <div className="flex h-screen bg-canvas">
      <div className={`w-full md:w-1/3 border-r border-border bg-surface flex flex-col ${
        (activeConversationId || isCreatingNew) ? 'hidden md:flex' : 'flex'
      }`}>
        <div className="px-5 py-4 border-b border-border bg-canvas">
          <button onClick={() => navigate('/app/settings')} className="flex items-center text-sm font-medium text-secondary hover:text-accent mb-3 w-fit transition-colors">
            <ArrowLeft className="w-4 h-4 mr-1.5" />
            {t('support.backToSettings', 'Back to Settings')}
          </button>
          <h2 className="text-lg font-bold text-primary tracking-tight">{t('settings.contactSupport', 'Contact Support')}</h2>
        </div>
        <div className="flex-1 overflow-y-auto p-4">
          <button 
            onClick={handleNewQuery}
            className="btn-primary w-full py-3 mb-4"
          >
            <Plus className="w-5 h-5" /> {t('support.newQuery', 'New Query')}
          </button>
          <SupportConversationList 
            conversations={conversations} 
            activeId={activeConversationId} 
            onSelect={handleSelectConversation} 
            loading={loading}
          />
        </div>
      </div>
      
      <div className={`w-full md:w-2/3 bg-surface flex flex-col ${
        (!activeConversationId && !isCreatingNew) ? 'hidden md:flex' : 'flex'
      }`}>
        {activeConversationId || isCreatingNew ? (
          <SupportConversationDetail 
            conversationId={activeConversationId}
            isNew={isCreatingNew}
            onBack={handleBack}
            onConversationCreated={(id) => {
              fetchConversations();
              setActiveConversationId(id);
              setIsCreatingNew(false);
            }}
          />
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-neutral p-8 text-center">
            <div className="w-14 h-14 rounded-2xl bg-surface-inactive flex items-center justify-center mb-4">
              <MessageSquare className="w-7 h-7 text-neutral" />
            </div>
            <p className="text-sm font-medium max-w-xs">{t('support.selectPrompt', 'Select a conversation or start a new query.')}</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default UserSupport;
