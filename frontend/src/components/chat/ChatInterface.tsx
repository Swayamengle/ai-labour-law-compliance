import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../../context/ChatContext';
import MessageBubble from './MessageBubble';
import { Send, Loader2 } from 'lucide-react';

const ChatInterface: React.FC = () => {
  const { activeChatId, activeChatMessages, isLoadingMessages, sendMessage, getComposerInput, setComposerInput } = useChat();
  const input = getComposerInput(activeChatId);
  const [isSending, setIsSending] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = (force = false, behavior: 'auto' | 'smooth' = 'smooth') => {
    if (!containerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = containerRef.current;
    
    // Auto-scroll if we are within 100px of the bottom, or if forced (like when user sends a message)
    const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
    
    if (force || isNearBottom) {
      messagesEndRef.current?.scrollIntoView({ behavior });
    }
  };

  const lastScrolledChatIdRef = useRef<number | null>(null);

  useEffect(() => {
    // Only attempt to scroll when messages are actually present and done loading
    if (!isLoadingMessages && activeChatMessages.length > 0) {
      if (lastScrolledChatIdRef.current !== activeChatId) {
        // First time rendering messages for this newly opened chat
        // Use setTimeout to ensure React has fully committed the DOM layout heights
        setTimeout(() => {
          scrollToBottom(true, 'auto');
        }, 0);
        lastScrolledChatIdRef.current = activeChatId;
      } else {
        // Normal receiving behavior for new messages (smooth scroll if already near bottom)
        scrollToBottom(false, 'smooth');
      }
    } else if (!isLoadingMessages && activeChatMessages.length === 0) {
      // Keep track even if we loaded an empty "New Analysis" chat
      lastScrolledChatIdRef.current = activeChatId;
    }
  }, [activeChatMessages, activeChatId, isLoadingMessages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;

    const message = input.trim();
    setComposerInput(activeChatId, ''); // Clear the composer synchronously
    setIsSending(true);
    
    // Force scroll to bottom on user send
    setTimeout(() => scrollToBottom(true), 50);
    
    await sendMessage(message);
    
    setIsSending(false);
    setTimeout(() => scrollToBottom(true), 50);
  };



  return (
    <div className="flex-1 flex flex-col bg-white dark:bg-slate-900 transition-colors">
      {/* Header */}
      <div className="p-4 border-b border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-sm z-10 flex items-center justify-between transition-colors">
        <h2 className="font-semibold text-slate-800 dark:text-slate-200">Legal Analysis Session</h2>
      </div>

      {/* Messages */}
      <div 
        ref={containerRef}
        className="flex-1 overflow-y-auto bg-white dark:bg-slate-900 transition-colors"
      >
        {isLoadingMessages ? (
          <div className="flex justify-center items-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
          </div>
        ) : activeChatMessages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-slate-400 dark:text-slate-500 p-8 text-center space-y-4">
            <p className="max-w-md">
              Start by uploading an employment contract from the panel on the right, or ask a general legal question.
            </p>
          </div>
        ) : (
          <div className="pb-8">
            {activeChatMessages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            {isSending && (
              <div className="py-6 bg-slate-50 dark:bg-slate-800 border-y border-slate-100 dark:border-slate-700 transition-colors">
                <div className="max-w-4xl mx-auto px-4 flex gap-4 md:gap-6">
                   <div className="flex-shrink-0 mt-1">
                      <div className="w-8 h-8 bg-accent text-white rounded-md flex items-center justify-center shadow-sm">
                        <Loader2 className="w-4 h-4 animate-spin" />
                      </div>
                   </div>
                   <div className="flex-1 min-w-0 flex items-center">
                      <span className="text-slate-400 dark:text-slate-500 text-sm animate-pulse">Analyzing...</span>
                   </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="p-4 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-700 transition-colors">
        <div className="max-w-4xl mx-auto relative">
          <form onSubmit={handleSubmit} className="relative flex items-end shadow-sm border border-slate-300 dark:border-slate-600 rounded-xl overflow-hidden focus-within:ring-2 focus-within:ring-accent focus-within:border-accent transition-all bg-white dark:bg-slate-800">
            <textarea
              value={input}
              onChange={(e) => setComposerInput(activeChatId, e.target.value)}
              placeholder="Ask about compliance or request a PDF report..."
              className="w-full max-h-32 min-h-[56px] py-3.5 pl-4 pr-12 resize-none focus:outline-none bg-transparent text-slate-800 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-500"
              rows={1}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
            />
            <button
              type="submit"
              disabled={!input.trim() || isSending}
              className="absolute right-2 bottom-2 p-2 bg-accent text-white rounded-lg hover:bg-accent-hover transition-colors disabled:opacity-50 disabled:bg-slate-300 dark:disabled:bg-slate-700 disabled:text-slate-500 dark:disabled:text-slate-500"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
          <div className="text-center mt-2 text-xs text-slate-400 dark:text-slate-500">
            AI can make mistakes. Please verify important information with a qualified legal professional.
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
