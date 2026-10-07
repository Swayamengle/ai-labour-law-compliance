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
    <div className="w-full max-w-2xl mx-auto mt-4 animate-in fade-in slide-in-from-bottom-4 duration-500 @media(prefers-reduced-motion){animate-none}">
      <div className="text-center mb-6">
        <h3 className="text-xl font-bold text-primary mb-1">{t(titleKey)}</h3>
        <p className="text-sm font-medium text-secondary">{t(subtitleKey)}</p>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 px-4 md:px-0">
        {suggestions.map((item) => (
          <button
            key={item.id}
            onClick={() => onSuggestionClick(t(item.descKey))}
            className="flex items-start gap-3 p-4 bg-surface rounded-md border border-border hover:border-accent hover:bg-surface-inactive transition-all text-left group shadow-sm focus:outline-none focus:ring-2 focus:ring-accent"
          >
            <div className="p-2 rounded-sm bg-canvas border border-border-strong group-hover:bg-surface group-hover:border-accent/30 transition-colors shrink-0">
              {item.icon}
            </div>
            <div>
              <h4 className="font-bold text-sm text-primary mb-1 group-hover:text-accent transition-colors">{t(item.titleKey)}</h4>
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
