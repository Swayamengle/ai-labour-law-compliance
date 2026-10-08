import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { useChat } from '../../context/ChatContext';
import { useTranslation } from '../../hooks/useTranslation';
import { Message } from '../../types';
import { Volume2, Square, Copy, Check } from 'lucide-react';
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
  const { typingMessageId, setTypingMessageId } = useChat();
  const { t, getVoiceLocale } = useTranslation();
  
  const isTyping = typingMessageId === message.id;
  const [displayedContent, setDisplayedContent] = useState(isTyping ? '' : message.content);
  const contentRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const rawContent = message.content === 'PROCESSING_WAIT_MESSAGE' 
      ? (t('chat.processingWaitMessage') || "Please wait while your document is being scanned. I'll be able to answer questions about it once processing is complete.")
      : message.content;

    if (isTyping) {
      let i = displayedContent.length; // Start from where we are in case of remount
      const fullText = rawContent;
      const chunkLength = Math.max(1, Math.floor(fullText.length / 40)); 
      
      const interval = setInterval(() => {
        i += chunkLength;
        if (i >= fullText.length) {
          setDisplayedContent(fullText);
          setTypingMessageId(null);
          clearInterval(interval);
        } else {
          setDisplayedContent(fullText.slice(0, i));
          
          // Auto-scroll naturally if the user is already near the bottom
          const scrollContainer = contentRef.current?.closest('.overflow-y-auto');
          if (scrollContainer) {
            const { scrollTop, scrollHeight, clientHeight } = scrollContainer;
            if (scrollHeight - scrollTop - clientHeight < 150) {
              scrollContainer.scrollTop = scrollHeight;
            }
          }
        }
      }, 30);
      
      return () => clearInterval(interval);
    } else {
      setDisplayedContent(rawContent);
    }
  }, [message.content, isTyping, setTypingMessageId, t]);

  const ttsSessionIdRef = useRef<number>(0);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  useEffect(() => {
    // Cleanup speech synthesis when unmounting
    return () => {
      // Invalidate any active session on unmount
      ttsSessionIdRef.current = 0;
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const toggleSpeech = () => {
    if (!('speechSynthesis' in window)) {
      alert(t("voice.ttsUnsupported"));
      return;
    }

    if (isSpeaking) {
      // Stop currently active speech
      ttsSessionIdRef.current = 0;
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
    } else {
      // Start new speech session
      const sessionId = Date.now();
      ttsSessionIdRef.current = sessionId;
      
      window.speechSynthesis.cancel();
      
      const locale = getVoiceLocale();
      let voices = window.speechSynthesis.getVoices();
      
      let selectedVoice = voices.find(v => v.lang === locale) || 
                          voices.find(v => v.lang.startsWith(locale.split('-')[0]));
      
      if (!selectedVoice && voices.length > 0) {
        selectedVoice = voices.find(v => v.lang === 'hi-IN') || 
                        voices.find(v => v.lang.startsWith('hi-'));
      }
      
      if (!selectedVoice && voices.length > 0) {
        alert(t("voice.ttsNoVoice"));
        return;
      }

      // Clean Markdown for speech
      let cleanText = message.content
        .replace(/```[\s\S]*?```/g, '') // code blocks
        .replace(/`([^`]+)`/g, '$1') // inline code
        .replace(/(\*\*|__)(.*?)\1/g, '$2') // bold
        .replace(/(\*|_)(.*?)\1/g, '$2') // italic
        .replace(/#+\s/g, '') // headers
        .replace(/\[([^\]]+)\]\([^\)]+\)/g, '$1') // links -> just text
        .replace(/(https?:\/\/[^\s]+)/g, ''); // raw urls

      // Safe client-side text chunking
      const paragraphs = cleanText.split(/\n+/);
      const chunks: string[] = [];
      const MAX_LENGTH = 200; // conservative size

      for (const p of paragraphs) {
        if (!p.trim()) continue;
        const sentences = p.split(/([.!?।|]+)/);
        let currentChunk = "";

        for (let i = 0; i < sentences.length; i += 2) {
          const sentence = sentences[i] + (sentences[i+1] || "");
          const trimmed = sentence.trim();
          if (!trimmed) continue;

          if (currentChunk.length + trimmed.length < MAX_LENGTH) {
            currentChunk += (currentChunk ? " " : "") + trimmed;
          } else {
            if (currentChunk) chunks.push(currentChunk);
            // If the single sentence is still too large, split by commas
            if (trimmed.length >= MAX_LENGTH) {
              const subparts = trimmed.split(/([,;:]+)/);
              let subChunk = "";
              for (let j = 0; j < subparts.length; j += 2) {
                const sub = subparts[j] + (subparts[j+1] || "");
                const subTrimmed = sub.trim();
                if (!subTrimmed) continue;
                
                if (subChunk.length + subTrimmed.length < MAX_LENGTH) {
                  subChunk += (subChunk ? " " : "") + subTrimmed;
                } else {
                  if (subChunk) chunks.push(subChunk);
                  subChunk = subTrimmed;
                }
              }
              if (subChunk) chunks.push(subChunk);
              currentChunk = "";
            } else {
              currentChunk = trimmed;
            }
          }
        }
        if (currentChunk) chunks.push(currentChunk);
      }

      if (chunks.length === 0) return;

      setIsSpeaking(true);
      let chunkIndex = 0;

      const speakNextChunk = () => {
        // Only continue if the session is still active
        if (ttsSessionIdRef.current !== sessionId) return;
        
        if (chunkIndex >= chunks.length) {
          setIsSpeaking(false);
          return;
        }

        const utterance = new SpeechSynthesisUtterance(chunks[chunkIndex]);
        // Keep utterance in ref to prevent garbage collection which can silence onend
        utteranceRef.current = utterance;
        
        if (selectedVoice) {
          utterance.voice = selectedVoice;
          utterance.lang = selectedVoice.lang;
        } else {
          utterance.lang = locale;
        }

        utterance.onend = () => {
          if (ttsSessionIdRef.current !== sessionId) return;
          chunkIndex++;
          // Minimal safe scheduling delay to prevent browser queue instability
          setTimeout(speakNextChunk, 20);
        };

        utterance.onerror = (e) => {
          if (ttsSessionIdRef.current !== sessionId) return;
          console.error("Speech synthesis chunk error:", e);
          setIsSpeaking(false);
        };

        window.speechSynthesis.speak(utterance);
      };

      speakNextChunk();
    }
  };

  const handleCopy = async () => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(message.content);
      } else {
        const textArea = document.createElement("textarea");
        textArea.value = message.content;
        textArea.style.position = "fixed";
        textArea.style.left = "-999999px";
        textArea.style.top = "-999999px";
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        try {
          document.execCommand('copy');
        } catch (err) {
          console.error('Fallback copy failed', err);
        }
        document.body.removeChild(textArea);
      }
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  return (
    <div className="py-2.5 md:py-3 transition-colors">
      <div className="max-w-4xl mx-auto px-4 flex gap-3.5 relative group">
        {isAI && (
          <div className="flex-shrink-0 pt-0.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent to-accent-hover text-white flex items-center justify-center shadow-[var(--shadow-soft)]">
              <span className="font-display font-semibold text-lg leading-none pt-0.5">§</span>
            </div>
          </div>
        )}

        {/* Content */}
        <div className={`flex-1 min-w-0 ${isUser ? 'flex justify-end' : ''}`}>
          <div className={isUser
            ? 'max-w-[88%] md:max-w-[78%] bg-accent-light rounded-2xl rounded-br-md px-5 py-3.5 shadow-[var(--shadow-soft)]'
            : 'min-w-0 flex-1'
          }>
          {isAI && (
            <div className="eyebrow text-neutral mb-1.5">LexJuris</div>
          )}

          <div ref={contentRef} className="prose prose-lex prose-sm md:prose-base max-w-none">
            {message.isGenerating ? (
              <div className="flex items-center gap-1.5 text-neutral h-6 py-1 not-prose">
                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce"></div>
              </div>
            ) : (
              <ReactMarkdown>{displayedContent}</ReactMarkdown>
            )}
          </div>

          {/* Compliance Dashboard (if metadata exists) */}
          {hasComplianceReport && (
            <div className="mt-6 max-sm:-ml-12 max-sm:w-[calc(100%+3rem)]">
              <ComplianceDashboard findings={message.response_metadata.findings} messageId={message.id} />
            </div>
          )}

          {/* Citations (if any) */}
          {message.sources && message.sources.length > 0 && (
            <div className="mt-4 pt-4 border-t hairline">
              <span className="eyebrow text-neutral mb-2.5 block">Sources</span>
              <div className="flex flex-wrap gap-2">
                {message.sources.map((source, idx) => (
                  <div key={idx} className="inline-flex items-center bg-surface border border-border rounded-full pl-3 pr-2.5 py-1 text-xs text-primary shadow-[var(--shadow-soft)] cursor-help hover:border-accent transition-colors" title={source.text}>
                    <span className="truncate max-w-[200px] font-semibold">{source.filename}</span>
                    {source.chunk_number && <span className="text-secondary ml-1 font-medium">#p{source.chunk_number}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Message Actions */}
          <div className="mt-3 flex items-center gap-1.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity max-sm:opacity-100">
            <button
              onClick={handleCopy}
              className="p-1.5 rounded-lg text-neutral hover:text-primary hover:bg-surface-inactive transition-colors flex items-center gap-1.5"
              title="Copy message"
            >
              {isCopied ? (
                <>
                  <Check className="w-4 h-4 text-[#22C55E]" />
                  <span className="text-xs font-bold text-[#22C55E]">Copied!</span>
                </>
              ) : (
                <>
                  <Copy className="w-4 h-4" />
                  <span className="text-xs font-bold sm:hidden">Copy</span>
                </>
              )}
            </button>
            <button
              onClick={toggleSpeech}
              className={`p-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${isSpeaking
                  ? 'text-accent bg-accent-light'
                  : 'text-neutral hover:text-primary hover:bg-surface-inactive'
                }`}
              title={isSpeaking ? "Stop Speaking" : "Read Aloud"}
            >
              {isSpeaking ? (
                <>
                  <Square className="w-4 h-4 fill-current" />
                  <span className="text-xs font-bold animate-pulse">Reading...</span>
                </>
              ) : (
                <>
                  <Volume2 className="w-4 h-4" />
                  <span className="text-xs font-bold sm:hidden">Read Aloud</span>
                </>
              )}
            </button>
          </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
