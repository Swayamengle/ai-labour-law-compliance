import React from 'react';
import { SupportConversation } from '../../api/support';
import { MessageSquare, Clock, Inbox } from 'lucide-react';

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
    return <div className="text-center text-neutral text-sm font-medium p-4">{t('support.loading', 'Loading...')}</div>;
  }

  if (conversations.length === 0) {
    return (
      <div className="text-center p-8">
        <div className="w-11 h-11 rounded-full bg-surface-inactive flex items-center justify-center mx-auto mb-3">
          <Inbox className="w-5 h-5 text-neutral" />
        </div>
        <p className="text-neutral text-sm font-medium">{t('support.noQueries', 'No support queries yet.')}</p>
      </div>
    );
  }

  return (
    <div className="space-y-2.5">
      {conversations.map((conv) => {
        const isActive = activeId === conv.id;
        return (
          <button
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            className={`w-full text-left p-4 rounded-2xl border transition-all duration-300 flex items-start gap-3.5 shadow-soft ${
              isActive 
                ? 'bg-accent-light border-accent/50 shadow-[var(--shadow-lift)]' 
                : 'bg-surface border-border hover:border-accent/40 hover:shadow-[var(--shadow-lift)] hover:-translate-y-0.5'
            }`}
          >
            <div className={`p-2 rounded-xl shrink-0 mt-0.5 ${isActive ? 'bg-surface' : 'bg-surface-inactive'}`}>
              <MessageSquare className={`w-5 h-5 ${isActive ? 'text-accent' : 'text-neutral'}`} />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex justify-between items-start mb-1 gap-2">
                <h3 className="font-bold text-primary text-sm truncate pr-2 tracking-tight">{conv.subject}</h3>
                {conv.unread_count > 0 && (
                  <span className="bg-red-600 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0">
                    {conv.unread_count} {t('support.unread', 'unread')}
                  </span>
                )}
              </div>
              {conv.last_message_preview && (
                <div className="text-xs text-neutral truncate mb-2 opacity-90">
                  {conv.last_message_preview}
                </div>
              )}
              <div className="flex items-center text-xs text-neutral">
                <span className={`px-2 py-0.5 rounded-full mr-2 font-bold text-[10px] uppercase tracking-wide ${conv.status === 'OPEN' ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300' : 'bg-surface-inactive text-neutral'}`}>
                  {conv.status === 'OPEN' ? t('support.open', 'OPEN') : t('support.closed', 'CLOSED')}
                </span>
                <Clock className="w-3 h-3 mr-1" />
                <span className="font-medium">{new Date(conv.last_message_at).toLocaleDateString()}</span>
              </div>
            </div>
          </button>
        );
      })}
    </div>
  );
};

export default SupportConversationList;
