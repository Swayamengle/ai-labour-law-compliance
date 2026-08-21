import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../../context/ChatContext';
import MessageBubble from './MessageBubble';
import { Send, Loader2 } from 'lucide-react';

const ChatInterface: React.FC = () => {
  const { activeChatId, activeChatMessages, isLoadingMessages, sendMessage } = useChat();
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [activeChatMessages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending || !activeChatId) return;

    const message = input.trim();
    setInput('');
    setIsSending(true);
    
    await sendMessage(message);
    
    setIsSending(false);
  };

  if (!activeChatId) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center bg-slate-50 text-slate-500">
        <div className="w-16 h-16 bg-white rounded-full flex items-center justify-center shadow-sm mb-4">
          <Send className="w-6 h-6 text-slate-300" />
        </div>
        <p>Select a chat from the sidebar or start a new analysis.</p>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-white">
      {/* Header */}
      <div className="p-4 border-b border-slate-200 bg-white shadow-sm z-10 flex items-center justify-between">
        <h2 className="font-semibold text-slate-800">Legal Analysis Session</h2>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto bg-white">
        {isLoadingMessages ? (
          <div className="flex justify-center items-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
          </div>
        ) : activeChatMessages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-slate-400 p-8 text-center space-y-4">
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
              <div className="py-6 bg-slate-50 border-y border-slate-100">
                <div className="max-w-4xl mx-auto px-4 flex gap-4 md:gap-6">
                   <div className="flex-shrink-0 mt-1">
                      <div className="w-8 h-8 bg-accent text-white rounded-md flex items-center justify-center shadow-sm">
                        <Loader2 className="w-4 h-4 animate-spin" />
                      </div>
                   </div>
                   <div className="flex-1 min-w-0 flex items-center">
                      <span className="text-slate-400 text-sm animate-pulse">Analyzing...</span>
                   </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="p-4 bg-white border-t border-slate-200">
        <div className="max-w-4xl mx-auto relative">
          <form onSubmit={handleSubmit} className="relative flex items-end shadow-sm border border-slate-300 rounded-xl overflow-hidden focus-within:ring-2 focus-within:ring-accent focus-within:border-accent transition-all bg-white">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about compliance or request a PDF report..."
              className="w-full max-h-32 min-h-[56px] py-3.5 pl-4 pr-12 resize-none focus:outline-none bg-transparent"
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
              className="absolute right-2 bottom-2 p-2 bg-accent text-white rounded-lg hover:bg-accent-hover transition-colors disabled:opacity-50 disabled:bg-slate-300 disabled:text-slate-500"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
          <div className="text-center mt-2 text-xs text-slate-400">
            AI can make mistakes. Please verify important information with a qualified legal professional.
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
