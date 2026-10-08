import React, { useState, useRef, useEffect } from 'react';
import { useChat } from '../../context/ChatContext';
import { useTranslation } from '../../hooks/useTranslation';
import MessageBubble from './MessageBubble';
import { Send, Loader2, Mic, MicOff, Paperclip, X, FileText } from 'lucide-react';
import ChatSuggestions from './ChatSuggestions';
import { documentApi } from '../../api/document';

// Access browser SpeechRecognition API
const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

const ChatInterface: React.FC = () => {
  const { 
    activeChatId, activeChatMessages, isLoadingMessages, sendMessage, 
    getComposerInput, setComposerInput, chats, attachDocument, 
    renameChat, activeChatDocuments, refreshActiveChat, refreshActiveDocuments
  } = useChat();
  const { t, getVoiceLocale } = useTranslation();
  const input = getComposerInput(activeChatId);
  const [isSending, setIsSending] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [imageAttachments, setImageAttachments] = useState<File[]>([]);
  const [stagedPdfs, setStagedPdfs] = useState<File[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [lastReportedDocId, setLastReportedDocId] = useState<number | null>(null);

  useEffect(() => {
    setImageAttachments([]);
    setStagedPdfs([]);
    setIsGenerating(false);
    setLastReportedDocId(null);
  }, [activeChatId]);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;

    for (const file of files) {
      if (file.type === 'application/pdf') {
        setStagedPdfs(prev => [...prev, file]);
      } else if (file.type.startsWith('image/')) {
        setImageAttachments(prev => [...prev, file]);
      }
    }
    
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const removeImage = (index: number) => {
    setImageAttachments(prev => prev.filter((_, i) => i !== index));
  };
  
  const removeStagedPdf = (index: number) => {
    setStagedPdfs(prev => prev.filter((_, i) => i !== index));
  };


  const handlePaste = (e: React.ClipboardEvent) => {
    const items = Array.from(e.clipboardData.items);
    let hasImage = false;
    const pastedImages: File[] = [];
    
    for (const item of items) {
      if (item.type.startsWith('image/')) {
        const file = item.getAsFile();
        if (file) {
          pastedImages.push(file);
          hasImage = true;
        }
      }
    }
    
    if (hasImage) {
      setImageAttachments(prev => [...prev, ...pastedImages]);
    }
  };

  // Voice to text state
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef<any>(null);
  const transcriptSnapshotRef = useRef<string>('');

  const handleGenerateCompliance = async () => {
    if (!activeChatId) return;
    setIsGenerating(true);
    try {
      const { chatApi } = await import('../../api/chat');
      await chatApi.generateComplianceReport(activeChatId);
      await refreshActiveChat(true); // Force refresh
      
      const docs = activeChatDocuments.filter(d => d.status.toUpperCase() === 'ACTIVE').map(d => d.document);
      if (docs.length > 0) {
        setLastReportedDocId(docs[docs.length - 1].id);
      }
    } catch (err: any) {
      console.error(err);
      alert(err.response?.data?.detail || 'Failed to generate compliance report.');
    } finally {
      setIsGenerating(false);
    }
  };

  const activeDocs = activeChatDocuments.filter(d => d.status.toUpperCase() === 'ACTIVE').map(d => d.document);
  const pdfDocs = activeDocs.filter(d => 
    d.content_type === 'application/pdf' || 
    d.content_type === 'application/x-pdf' || 
    d.original_filename?.toLowerCase().endsWith('.pdf')
  );
  const hasReadyPdf = pdfDocs.some(d => d.extraction_status?.toUpperCase() === 'TEXT_EXTRACTED');
  const hasProcessingPdf = pdfDocs.some(d => {
    const status = d.extraction_status?.toUpperCase();
    return status && ['PENDING', 'EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(status);
  });
  const hasComplianceReportInChat = activeChatMessages.some(msg => !!msg.response_metadata?.findings);
  const canGenerateCompliance = hasReadyPdf && !hasProcessingPdf && !hasComplianceReportInChat;

  // Poll for document progress specifically for mobile UI if it's processing
  useEffect(() => {
    let pollInterval: ReturnType<typeof setInterval>;
    const hasAnyProcessing = activeDocs.some(d => {
      const status = d.extraction_status?.toUpperCase();
      return status && ['PENDING', 'EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(status);
    });
    if (hasAnyProcessing) {
      pollInterval = setInterval(() => {
        refreshActiveDocuments();
      }, 3000);
    }
    return () => {
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [activeDocs, refreshActiveDocuments]);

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
    if ((!input.trim() && imageAttachments.length === 0 && stagedPdfs.length === 0) || isSending) return;

    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
    }

    const message = input.trim();
    setComposerInput(activeChatId, ''); // Clear the composer synchronously
    
    const pdfsToUpload = [...stagedPdfs];
    const imagesToUpload = [...imageAttachments];
    setStagedPdfs([]); // Clear the staged PDFs
    setImageAttachments([]); // Clear the image attachments for future pipeline
    setIsSending(true);

    setTimeout(() => scrollToBottom(true), 50);

    for (const file of pdfsToUpload) {
      try {
        const doc = await documentApi.uploadDocument(file);
        if (activeChatId) {
          await attachDocument(doc.id);
          const currentChat = chats.find(c => c.id === activeChatId);
          if (currentChat && currentChat.title === 'New Analysis') {
            const title = file.name.replace(/\.pdf$/i, '');
            await renameChat(activeChatId, title);
          }
        }
      } catch(err) {
        console.error("PDF upload failed", err);
        alert(t("doc.uploadError") || "PDF upload failed");
        setStagedPdfs(prev => [...prev, file]); // Restore failed pdf to staged state
      }
    }

    for (const file of imagesToUpload) {
      try {
        const doc = await documentApi.uploadDocument(file);
        if (activeChatId) {
          await attachDocument(doc.id);
          const currentChat = chats.find(c => c.id === activeChatId);
          if (currentChat && currentChat.title === 'New Analysis') {
            const title = file.name.replace(/\.[a-zA-Z0-9]+$/i, '');
            await renameChat(activeChatId, title);
          }
        }
      } catch(err) {
        console.error("Image upload failed", err);
        alert(t("doc.uploadError") || "Image upload failed");
        setImageAttachments(prev => [...prev, file]); // Restore failed image to staged state
      }
    }

    let finalMessage = message;
    if (imagesToUpload.length > 0) {
      const attachmentText = imagesToUpload.map(f => `📷 **${f.name}**`).join('  \n');
      finalMessage = `${attachmentText}\n\n${message}`.trim();
    }

    if (finalMessage) {
      await sendMessage(finalMessage);
    }

    setIsSending(false);
    setTimeout(() => scrollToBottom(true), 50);
  };

  return (
    <div className="flex-1 flex flex-col h-full min-w-0 min-h-0 bg-canvas transition-colors">
      {/* Header */}
      <div className="px-5 py-3.5 border-b hairline bg-surface/80 backdrop-blur-md z-10 flex items-center justify-between transition-colors shrink-0">
        <div className="flex items-center gap-2.5">
          <span className="w-2 h-2 rounded-full bg-accent animate-pulse-soft"></span>
          <h2 className="font-semibold text-[15px] text-primary tracking-tight">Legal Analysis Session</h2>
        </div>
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
          <div className="flex flex-col items-center justify-center h-full text-secondary p-4 md:p-8 text-center space-y-4 overflow-y-auto min-h-0">
            <div className="flex flex-col items-center justify-center max-w-3xl w-full mx-auto my-auto py-8">
              <ChatSuggestions 
                onSuggestionClick={(text) => {
                  setComposerInput(activeChatId, text);
                }}
              />
            </div>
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

      {/* Mobile Document Status (visible only on small screens) */}
      {activeDocs.length > 0 && lastReportedDocId !== activeDocs[activeDocs.length - 1].id && !hasComplianceReportInChat && (
        <div className="md:hidden bg-surface border-t border-border p-3 shrink-0 flex flex-col gap-2 shadow-sm relative z-10">
          {activeDocs.map(doc => {
            const isProcessing = ['EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(doc.extraction_status?.toUpperCase() || '');
            const isComplete = doc.extraction_status?.toUpperCase() === 'TEXT_EXTRACTED';
            const isLastDoc = doc.id === activeDocs[activeDocs.length - 1].id;
            
            return (
              <div key={doc.id} className="flex flex-col gap-2 bg-canvas p-3 rounded-xl border border-border">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-accent shrink-0" />
                  <span className="font-bold text-sm text-primary truncate flex-1">{doc.original_filename}</span>
                  {isLastDoc && (
                    <button
                      onClick={handleGenerateCompliance}
                      disabled={isGenerating || !canGenerateCompliance}
                      className={`shrink-0 py-1.5 px-3.5 rounded-full font-semibold text-xs transition-all flex items-center gap-1.5 disabled:opacity-50 ${
                        !canGenerateCompliance
                          ? 'bg-surface-inactive text-neutral cursor-not-allowed border border-border'
                          : isGenerating
                          ? 'bg-primary text-surface cursor-wait'
                          : 'btn-primary'
                      }`}
                    >
                      {isGenerating && <Loader2 className="w-3 h-3 animate-spin" />}
                      Generate Report
                    </button>
                  )}
                </div>
                {isProcessing && doc.extraction_progress !== undefined && (
                  <div className="flex flex-col gap-1">
                    <div className="flex justify-between items-center text-xs">
                      <span className="text-secondary font-medium">Processing document...</span>
                      <span className="text-primary font-bold">{doc.extraction_progress}%</span>
                    </div>
                    <div className="w-full bg-border-strong rounded-full h-1.5 overflow-hidden">
                      <div className="bg-primary h-1.5 rounded-full transition-all duration-300" style={{ width: `${doc.extraction_progress}%` }}></div>
                    </div>
                  </div>
                )}
                {isComplete && (
                  <div className="text-xs font-bold text-[#22C55E]">
                    Document processed successfully
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Input */}
      <div className="px-4 sm:px-6 pb-5 pt-3 bg-surface border-t hairline transition-colors shrink-0">
        <div className="max-w-4xl mx-auto relative">
          <form onSubmit={handleSubmit} className="relative flex flex-col bg-surface border border-border-strong rounded-2xl overflow-hidden focus-within:border-accent focus-within:ring-4 focus-within:ring-accent/15 transition-all shadow-[var(--shadow-lift)]">
            {(stagedPdfs.length > 0 || imageAttachments.length > 0) && (
              <div className="flex flex-wrap gap-2 p-3 pb-0">
                {stagedPdfs.map((file, i) => (
                  <div key={`staged-${i}`} className="flex items-center gap-2 bg-canvas border border-border rounded-xl px-2.5 py-1.5 text-sm shadow-[var(--shadow-soft)] group">
                    <FileText className="w-4 h-4 text-accent shrink-0" />
                    <span className="font-semibold text-primary max-w-[120px] truncate">{file.name}</span>
                    <button type="button" onClick={() => removeStagedPdf(i)} className="text-secondary hover:text-[#EF4444] opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-opacity">
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
                {imageAttachments.map((file, i) => {
                  const url = URL.createObjectURL(file);
                  return (
                    <div key={i} className="relative group bg-canvas border border-border rounded-xl overflow-hidden w-16 h-16 shadow-[var(--shadow-soft)] flex items-center justify-center shrink-0">
                      <img src={url} alt={file.name} className="w-full h-full object-cover" onLoad={() => URL.revokeObjectURL(url)} />
                      <button type="button" onClick={() => removeImage(i)} className="absolute top-1 right-1 p-0.5 bg-black/60 hover:bg-[#EF4444] text-white rounded-md opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-opacity">
                        <X className="w-3 h-3" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
            
            <div className="flex items-end w-full">
              <input 
                type="file" 
                multiple 
                accept="application/pdf,image/png,image/jpeg,image/webp" 
                className="hidden" 
                ref={fileInputRef}
                onChange={handleFileUpload}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="mb-2 ml-2 p-2.5 text-secondary hover:text-accent hover:bg-accent-light transition-colors shrink-0 rounded-xl"
                title="Only PDF and image files can be attached for now."
              >
                <Paperclip className="w-5 h-5" />
              </button>

              <textarea
                value={input}
                onChange={(e) => setComposerInput(activeChatId, e.target.value)}
                onPaste={handlePaste}
                placeholder={t("chat.placeholder")}
                className="w-full max-h-32 min-h-[56px] py-3.5 px-3 resize-none focus:outline-none bg-transparent text-primary placeholder-neutral font-medium"
                rows={1}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit(e);
                  }
                }}
              />
              <div className="mb-2 mr-2 flex items-center gap-1.5 shrink-0">
                <button
                  type="button"
                  onClick={toggleListening}
                  className={`p-2.5 rounded-xl transition-colors ${isListening
                      ? 'bg-[#FEF2F2] dark:bg-[#7F1D1D]/20 text-[#B91C1C] dark:text-[#F87171]'
                      : 'text-secondary hover:text-accent hover:bg-accent-light'
                    }`}
                  title={isListening ? "Stop Listening" : "Voice Input"}
                >
                  {isListening ? <MicOff className="w-5 h-5 animate-pulse" /> : <Mic className="w-5 h-5" />}
                </button>

                <button
                  type="submit"
                  disabled={(!input.trim() && imageAttachments.length === 0 && stagedPdfs.length === 0) || isSending}
                  className="btn-primary p-2.5"
                >
                  <Send className="w-5 h-5" />
                </button>
              </div>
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
