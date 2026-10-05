import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { Message } from '../../types';
import { User, Volume2, Square, Copy, Check } from 'lucide-react';
import ComplianceDashboard from '../compliance/ComplianceDashboard';

interface MessageBubbleProps {
  message: Message;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === 'user';
  const isAI = message.role === 'assistant';
  
  // Check if this message contains a compliance report in its metadata
  const hasComplianceReport = message.response_metadata && message.response_metadata.type === 'compliance_report';

  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isCopied, setIsCopied] = useState(false);

  useEffect(() => {
    // Cleanup speech synthesis when unmounting
    return () => {
      if (isSpeaking) {
        window.speechSynthesis.cancel();
      }
    };
  }, [isSpeaking]);

  const toggleSpeech = () => {
    if (!('speechSynthesis' in window)) {
      alert("Text-to-speech is not supported in this browser.");
      return;
    }

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
    } else {
      // Cancel any ongoing speech
      window.speechSynthesis.cancel();
      
      // We only want to read the text content, not the markdown syntax or dashboard
      const utterance = new SpeechSynthesisUtterance(message.content);
      
      utterance.onend = () => {
        setIsSpeaking(false);
      };
      
      utterance.onerror = () => {
        setIsSpeaking(false);
      };

      setIsSpeaking(true);
      window.speechSynthesis.speak(utterance);
    }
  };

  const handleCopy = async () => {
    if (!navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(message.content);
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  return (
    <div className={`py-6 ${isAI ? 'bg-surface border-y border-border' : 'bg-surface-inactive'} transition-colors`}>
      <div className="max-w-4xl mx-auto px-4 flex gap-4 md:gap-6 relative group">
        <div className="flex-shrink-0 mt-1">
          {isAI ? (
            <div className="w-8 h-8 bg-primary text-surface rounded-sm flex items-center justify-center shadow-sm">
              <span className="font-serif font-bold text-sm">§</span>
            </div>
          ) : (
            <div className="w-8 h-8 bg-accent text-surface rounded-sm flex items-center justify-center shadow-sm">
              <User className="w-5 h-5" />
            </div>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0 prose prose-slate prose-sm md:prose-base prose-p:leading-relaxed">
          <div className="text-sm font-bold text-primary mb-1">
            {isUser ? 'You' : 'LexJuris'}
          </div>
          
          <div className="text-primary font-medium">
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
            <div className="mt-4 pt-4 border-t border-border">
              <span className="text-xs font-bold text-neutral uppercase tracking-wider mb-2 block">Sources</span>
              <div className="flex flex-wrap gap-2">
                {message.sources.map((source, idx) => (
                  <div key={idx} className="inline-flex items-center bg-canvas border border-border-strong rounded-sm px-3 py-1 text-xs text-primary shadow-sm cursor-help hover:border-primary transition-colors" title={source.text}>
                    <span className="truncate max-w-[200px] font-bold">{source.filename}</span>
                    {source.chunk_number && <span className="text-secondary ml-1">#p{source.chunk_number}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Message Actions */}
          <div className="mt-4 flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={handleCopy}
              className="p-1.5 rounded-sm text-neutral hover:text-primary hover:bg-border transition-colors flex items-center gap-1.5"
              title="Copy message"
            >
              {isCopied ? (
                <>
                  <Check className="w-4 h-4 text-[#22C55E]" />
                  <span className="text-xs font-bold text-[#22C55E]">Copied!</span>
                </>
              ) : (
                <Copy className="w-4 h-4" />
              )}
            </button>
            <button
              onClick={toggleSpeech}
              className={`p-1.5 rounded-sm transition-colors flex items-center gap-1.5 ${
                isSpeaking 
                  ? 'text-primary bg-border-strong' 
                  : 'text-neutral hover:text-primary hover:bg-border'
              }`}
              title={isSpeaking ? "Stop Speaking" : "Read Aloud"}
            >
              {isSpeaking ? (
                <>
                  <Square className="w-4 h-4 fill-current" />
                  <span className="text-xs font-bold animate-pulse">Reading...</span>
                </>
              ) : (
                <Volume2 className="w-4 h-4" />
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
