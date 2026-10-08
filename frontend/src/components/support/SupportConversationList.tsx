import React from 'react';
import { SupportConversation } from '../../api/support';
import { MessageSquare, Clock } from 'lucide-react';

import { useTranslation } from '../../hooks/useTranslation';

interface Props {
  conversations: SupportConversation[];
  activeId: number | null;
  onSelect: (id: number) => void;
  loading: boolean;
}

const SupportConversationList: React.FC<Props> = ({ conversations, activeId, onSelect, loading }) => {
  const { t } = useTranslation();

  if (loading) {
    return <div className="text-center text-[#94A3B8] p-4">{t('support.loading', 'Loading...')}</div>;
  }

  if (conversations.length === 0) {
    return <div className="text-center text-[#94A3B8] p-4">{t('support.noQueries', 'No support queries yet.')}</div>;
  }

  return (
    <div className="space-y-2">
      {conversations.map((conv) => (
        <button
          key={conv.id}
          onClick={() => onSelect(conv.id)}
          className={`w-full text-left p-4 rounded-md border transition-colors flex items-start gap-3 ${
            activeId === conv.id 
              ? 'bg-[#1E293B] border-accent' 
              : 'bg-[#0F172A] border-[#334155] hover:border-[#475569]'
          }`}
        >
          <div className="mt-1">
            <MessageSquare className={`w-5 h-5 ${activeId === conv.id ? 'text-accent' : 'text-[#94A3B8]'}`} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex justify-between items-start mb-1">
              <h3 className="font-bold text-white truncate pr-2">{conv.subject}</h3>
              {conv.unread_count > 0 && (
                <span className="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0">
                  {conv.unread_count} {t('support.unread', 'unread')}
                </span>
              )}
            </div>
            {conv.last_message_preview && (
              <div className="text-xs text-[#94A3B8] truncate mb-1.5 opacity-80">
                {conv.last_message_preview}
              </div>
            )}
            <div className="flex items-center text-xs text-[#94A3B8]">
              <span className={`px-1.5 py-0.5 rounded-sm mr-2 font-bold ${conv.status === 'OPEN' ? 'bg-green-900/30 text-green-400' : 'bg-gray-800 text-gray-400'}`}>
                {conv.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
              </span>
              <Clock className="w-3 h-3 mr-1" />
              <span>{new Date(conv.last_message_at).toLocaleDateString()}</span>
            </div>
          </div>
        </button>
      ))}
    </div>
  );
};

export default SupportConversationList;
