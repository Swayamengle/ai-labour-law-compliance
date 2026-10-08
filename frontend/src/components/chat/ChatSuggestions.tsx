import React from 'react';
import { useTranslation } from '../../hooks/useTranslation';
import { AlertTriangle, Scale, IndianRupee, FileText, Search, ShieldAlert, FileWarning, HelpCircle } from 'lucide-react';
import { useChat } from '../../context/ChatContext';

interface ChatSuggestionsProps {
  onSuggestionClick: (text: string) => void;
}

const ChatSuggestions: React.FC<ChatSuggestionsProps> = ({ onSuggestionClick }) => {
  const { t } = useTranslation();
  const { activeChatDocuments } = useChat();

  const hasDocuments = activeChatDocuments && activeChatDocuments.length > 0;

  const generalSuggestions = [
    {
      id: 'general1',
      icon: <AlertTriangle className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.general.card1.title',
      descKey: 'suggestions.general.card1.desc'
    },
    {
      id: 'general2',
      icon: <Scale className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.general.card2.title',
      descKey: 'suggestions.general.card2.desc'
    },
    {
      id: 'general3',
      icon: <IndianRupee className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.general.card3.title',
      descKey: 'suggestions.general.card3.desc'
    },
    {
      id: 'general4',
      icon: <FileText className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.general.card4.title',
      descKey: 'suggestions.general.card4.desc'
    }
  ];

  const documentSuggestions = [
    {
      id: 'doc1',
      icon: <ShieldAlert className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.document.card1.title',
      descKey: 'suggestions.document.card1.desc'
    },
    {
      id: 'doc2',
      icon: <FileWarning className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.document.card2.title',
      descKey: 'suggestions.document.card2.desc'
    },
    {
      id: 'doc3',
      icon: <Search className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.document.card3.title',
      descKey: 'suggestions.document.card3.desc'
    },
    {
      id: 'doc4',
      icon: <HelpCircle className="w-5 h-5 text-accent" />,
      titleKey: 'suggestions.document.card4.title',
      descKey: 'suggestions.document.card4.desc'
    }
  ];

  const suggestions = hasDocuments ? documentSuggestions : generalSuggestions;
  const titleKey = hasDocuments ? 'suggestions.document.title' : 'suggestions.general.title';
  const subtitleKey = hasDocuments ? 'suggestions.document.subtitle' : 'suggestions.general.subtitle';

  return (
    <div className="w-full max-w-2xl mx-auto mt-6 animate-fade-up px-4 md:px-0">
      <div className="text-center mb-8">
        <h3 className="font-display text-3xl md:text-4xl text-primary mb-3 tracking-tight">{t(titleKey)}</h3>
        <p className="text-sm font-medium text-secondary max-w-md mx-auto leading-relaxed">{t(subtitleKey)}</p>
      </div>
      
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {suggestions.map((item, idx) => (
          <button
            key={item.id}
            onClick={() => onSuggestionClick(t(item.descKey))}
            style={{ animationDelay: `${idx * 80}ms` }}
            className="animate-fade-up flex items-start gap-4 p-5 bg-surface rounded-2xl border border-border shadow-soft hover:shadow-[var(--shadow-lift)] hover:-translate-y-1 hover:border-accent/40 transition-all duration-300 text-left group"
          >
            <div className="p-2.5 rounded-xl bg-accent-light border border-accent/20 group-hover:scale-105 transition-transform duration-300 shrink-0">
              {item.icon}
            </div>
            <div className="min-w-0">
              <h4 className="font-bold text-sm text-primary mb-1.5 group-hover:text-accent transition-colors">{t(item.titleKey)}</h4>
              <p className="text-xs font-medium text-secondary leading-relaxed line-clamp-2">
                {t(item.descKey)}
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
};

export default ChatSuggestions;
