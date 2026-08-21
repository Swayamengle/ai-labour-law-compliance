import React from 'react';
import ReactMarkdown from 'react-markdown';
import { Message } from '../../types';
import { User } from 'lucide-react';
import ComplianceDashboard from '../compliance/ComplianceDashboard';

interface MessageBubbleProps {
  message: Message;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === 'user';
  const isAI = message.role === 'assistant';
  
  // Check if this message contains a compliance report in its metadata
  const hasComplianceReport = message.response_metadata && message.response_metadata.type === 'compliance_report';

  return (
    <div className={`py-6 ${isAI ? 'bg-slate-50 dark:bg-slate-800 border-y border-slate-100 dark:border-slate-700' : 'bg-white dark:bg-slate-900'} transition-colors`}>
      <div className="max-w-4xl mx-auto px-4 flex gap-4 md:gap-6">
        <div className="flex-shrink-0 mt-1">
          {isAI ? (
            <div className="w-8 h-8 bg-accent text-white rounded-md flex items-center justify-center shadow-sm">
              <span className="font-serif font-bold text-sm">§</span>
            </div>
          ) : (
            <div className="w-8 h-8 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 rounded-full flex items-center justify-center shadow-sm">
              <User className="w-5 h-5" />
            </div>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0 prose prose-slate dark:prose-invert prose-sm md:prose-base prose-p:leading-relaxed prose-pre:bg-slate-800 dark:prose-pre:bg-slate-900 prose-pre:text-slate-50">
          <div className="text-sm font-semibold text-slate-800 dark:text-slate-200 mb-1">
            {isUser ? 'You' : 'Legal AI'}
          </div>
          
          <div className="prose prose-slate dark:prose-invert prose-sm md:prose-base max-w-none text-slate-700 dark:text-slate-300">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>

          {/* Compliance Dashboard (if metadata exists) */}
          {hasComplianceReport && (
            <div className="mt-6">
              <ComplianceDashboard findings={message.response_metadata.findings} messageId={message.id} />
            </div>
          )}

          {/* Citations (if any) */}
          {message.sources && message.sources.length > 0 && (
            <div className="mt-4 pt-4 border-t border-slate-200">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 block">Sources</span>
              <div className="flex flex-wrap gap-2">
                {message.sources.map((source, idx) => (
                  <div key={idx} className="inline-flex items-center bg-white border border-slate-200 rounded-full px-3 py-1 text-xs text-slate-600 shadow-sm cursor-help" title={source.text}>
                    <span className="truncate max-w-[200px]">{source.filename}</span>
                    {source.chunk_number && <span className="text-slate-400 ml-1">#p{source.chunk_number}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
