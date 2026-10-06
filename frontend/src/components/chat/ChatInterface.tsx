import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../../context/ChatContext';
import { useTranslation } from '../../hooks/useTranslation';
import MessageBubble from './MessageBubble';
import { Send, Loader2, Mic, MicOff } from 'lucide-react';

// Access browser SpeechRecognition API
const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

const ChatInterface: React.FC = () => {
  const { activeChatId, activeChatMessages, isLoadingMessages, sendMessage, getComposerInput, setComposerInput } = useChat();
  const { t, getVoiceLocale } = useTranslation();
  const input = getComposerInput(activeChatId);
  const [isSending, setIsSending] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Voice to text state
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);
  const transcriptSnapshotRef = useRef<string>('');

  const scrollToBottom = (force = false, behavior: 'auto' | 'smooth' = 'smooth') => {
    if (!containerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = containerRef.current;

    const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
    if (force || isNearBottom) {
      messagesEndRef.current?.scrollIntoView({ behavior });
    }
  };

  const lastScrolledChatIdRef = useRef<number | null>(null);

  useEffect(() => {
    if (!isLoadingMessages && activeChatMessages.length > 0) {
      if (lastScrolledChatIdRef.current !== activeChatId) {
        setTimeout(() => scrollToBottom(true, 'auto'), 0);
        lastScrolledChatIdRef.current = activeChatId;
      } else {
        scrollToBottom(false, 'smooth');
      }
    } else if (!isLoadingMessages && activeChatMessages.length === 0) {
      lastScrolledChatIdRef.current = activeChatId;
    }
  }, [activeChatMessages, activeChatId, isLoadingMessages]);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.abort();
        recognitionRef.current = null;
      }
    };
  }, []);

  const toggleListening = () => {
    if (!SpeechRecognition) {
      alert(t("voice.unsupported"));
      return;
    }

    if (isListening) {
      // USER STOPPED
      if (recognitionRef.current) {
        recognitionRef.current.stop();
        recognitionRef.current = null;
      }
      setIsListening(false);
    } else {
      // START NEW SESSION
      try {
        if (recognitionRef.current) {
          recognitionRef.current.abort();
        }

        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = getVoiceLocale();

        // Snapshot the current input right before we start listening
        transcriptSnapshotRef.current = getComposerInput(activeChatId);

        recognition.onresult = (event: any) => {
          let finalSegment = '';
          let interimSegment = '';
          
          for (let i = 0; i < event.results.length; ++i) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalSegment += transcript + ' ';
            } else {
              interimSegment += transcript;
            }
          }
          
          const currentSnapshot = transcriptSnapshotRef.current;
          const space = currentSnapshot && !currentSnapshot.endsWith(' ') && (finalSegment || interimSegment) ? ' ' : '';
          setComposerInput(activeChatId, currentSnapshot + space + finalSegment + interimSegment);
        };

        recognition.onend = () => {
          // NATURAL END
          if (recognitionRef.current === recognition) {
            setIsListening(false);
            recognitionRef.current = null;
          }
        };

        recognition.onerror = (event: any) => {
          console.error("Speech recognition error", event.error);
          if (event.error === 'not-allowed') {
            alert(t("voice.micDenied"));
          } else if (event.error !== 'aborted') {
            alert(t("voice.micError"));
          }
          if (recognitionRef.current === recognition) {
            setIsListening(false);
            recognitionRef.current = null;
          }
        };

        recognitionRef.current = recognition;
        recognition.start();
        setIsListening(true);
      } catch (err) {
        console.error(err);
        if (recognitionRef.current) {
          recognitionRef.current.abort();
          recognitionRef.current = null;
        }
        setIsListening(false);
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;

    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
    }

    const message = input.trim();
    setComposerInput(activeChatId, ''); // Clear the composer synchronously
    setIsSending(true);

    setTimeout(() => scrollToBottom(true), 50);

    await sendMessage(message);

    setIsSending(false);
    setTimeout(() => scrollToBottom(true), 50);
  };

  return (
    <div className="flex-1 flex flex-col h-full min-w-0 min-h-0 bg-canvas transition-colors">
      {/* Header */}
      <div className="p-4 border-b border-border bg-surface shadow-sm z-10 flex items-center justify-between transition-colors shrink-0">
        <h2 className="font-bold text-primary">Legal Analysis Session</h2>
      </div>

      {/* Messages */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto bg-canvas transition-colors min-h-0"
      >
        {isLoadingMessages ? (
          <div className="flex justify-center items-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-neutral" />
          </div>
        ) : activeChatMessages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-secondary p-8 text-center space-y-4">
            <p className="max-w-md font-bold">
              {t("chat.empty")}
            </p>
          </div>
        ) : (
          <div className="pb-8">
            {activeChatMessages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="p-4 bg-surface border-t border-border transition-colors shrink-0">
        <div className="max-w-4xl mx-auto relative">
          <form onSubmit={handleSubmit} className="relative flex items-end shadow-sm border border-border-strong rounded-md overflow-hidden focus-within:ring-2 focus-within:ring-primary focus-within:border-primary transition-all bg-canvas">
            <textarea
              value={input}
              onChange={(e) => setComposerInput(activeChatId, e.target.value)}
              placeholder={t("chat.placeholder")}
              className="w-full max-h-32 min-h-[56px] py-3.5 pl-4 pr-24 resize-none focus:outline-none bg-transparent text-primary placeholder-neutral font-bold"
              rows={1}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
            />
            <div className="absolute right-2 bottom-2 flex items-center gap-2">
              <button
                type="button"
                onClick={toggleListening}
                className={`p-2 rounded-sm transition-colors ${isListening
                    ? 'bg-[#FEF2F2] dark:bg-[#7F1D1D]/20 text-[#B91C1C] dark:text-[#F87171]'
                    : 'bg-surface text-secondary hover:text-primary'
                  }`}
                title={isListening ? "Stop Listening" : "Voice Input"}
              >
                {isListening ? <MicOff className="w-5 h-5 animate-pulse" /> : <Mic className="w-5 h-5" />}
              </button>

              <button
                type="submit"
                disabled={!input.trim() || isSending}
                className="p-2 bg-primary text-surface rounded-sm hover:bg-primary-hover transition-colors disabled:opacity-50 disabled:bg-border disabled:text-neutral"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </form>
          <div className="text-center mt-2 text-[10px] uppercase tracking-widest text-neutral font-bold">
            LexJuris AI can make mistakes. Please verify important information with a qualified legal professional.
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
