import React, { useState, useEffect } from 'react';
import { SupportConversation } from '../api/support';
import SupportConversationList from '../components/support/SupportConversationList';
import SupportConversationDetail from '../components/support/SupportConversationDetail';
import { getUserConversations } from '../api/support';
import { ArrowLeft } from 'lucide-react';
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
    <div className="flex h-screen bg-[#0A0D11]">
      <div className={`w-full md:w-1/3 border-r border-[#334155] bg-[#0A0D11] flex flex-col ${
        (activeConversationId || isCreatingNew) ? 'hidden md:flex' : 'flex'
      }`}>
        <div className="p-4 border-b border-[#334155] flex flex-col">
          <button onClick={() => navigate('/app/settings')} className="flex items-center text-sm text-[#94A3B8] hover:text-accent mb-3 w-fit">
            <ArrowLeft className="w-4 h-4 mr-1" />
            {t('support.backToSettings', 'Back to Settings')}
          </button>
          <h2 className="text-lg font-bold text-white">{t('settings.contactSupport', 'Contact Support')}</h2>
        </div>
        <div className="flex-1 overflow-y-auto p-4">
          <button 
            onClick={handleNewQuery}
            className="w-full bg-[#1E293B] hover:bg-[#334155] text-white font-bold py-3 px-4 rounded-md mb-4 border border-[#475569] transition-colors"
          >
            + {t('support.newQuery', 'New Query')}
          </button>
          <SupportConversationList 
            conversations={conversations} 
            activeId={activeConversationId} 
            onSelect={handleSelectConversation} 
            loading={loading}
          />
        </div>
      </div>
      
      <div className={`w-full md:w-2/3 bg-[#0F172A] flex flex-col ${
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
          <div className="flex-1 flex items-center justify-center text-[#94A3B8] p-4 text-center">
            <p>{t('support.selectPrompt', 'Select a conversation or start a new query.')}</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default UserSupport;
