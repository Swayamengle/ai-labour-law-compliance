import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, FileText, Loader2, CheckCircle2, AlertCircle, Trash2 } from 'lucide-react';
import { useChat } from '../../context/ChatContext';
import { documentApi } from '../../api/document';
import { useTranslation } from '../../hooks/useTranslation';

const DocumentPanel: React.FC = () => {
  const { t } = useTranslation();
  const { activeChatId, activeChatDocuments, activeChatMessages, attachDocument, detachDocument, refreshActiveChat, refreshActiveDocuments, chats, renameChat } = useChat();
  const [isUploading, setIsUploading] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationPhase, setGenerationPhase] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const activeDocs = activeChatDocuments
    .filter(d => d.status.toUpperCase() === 'ACTIVE')
    .map(d => d.document);

  const pdfDocs = activeDocs.filter(d => 
    d.content_type === 'application/pdf' || 
    d.content_type === 'application/x-pdf' || 
    d.original_filename?.toLowerCase().endsWith('.pdf')
  );
  const hasReadyPdf = pdfDocs.some(d => d.extraction_status?.toUpperCase() === 'TEXT_EXTRACTED');
  
  const hasProcessingPdf = pdfDocs.some(
    d => {
      const status = d.extraction_status?.toUpperCase();
      return status && ['PENDING', 'EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(status);
    }
  );

  const hasComplianceReportInChat = activeChatMessages && activeChatMessages.some(msg => !!msg.response_metadata?.findings);

  const canGenerateCompliance = hasReadyPdf && !hasProcessingPdf && !hasComplianceReportInChat;

  // Bug 1 Fix: Reset local processing/uploading states when switching chats
  useEffect(() => {
    setIsUploading(false);
    setIsGenerating(false);
    setGenerationPhase('');
    setError(null);
  }, [activeChatId]);

  // Polling for document status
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

  // Simulated progress phases for better UX
  useEffect(() => {
    let timeoutIds: ReturnType<typeof setTimeout>[] = [];
    if (isGenerating) {
      setGenerationPhase('Initializing engine...');
      timeoutIds.push(setTimeout(() => setGenerationPhase('Loading document context...'), 1500));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Retrieving workplace laws...'), 3500));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Comparing contract clauses...'), 6000));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Evaluating compliance...'), 9000));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Finalizing report...'), 12000));
    }
    return () => {
      timeoutIds.forEach(clearTimeout);
    };
  }, [isGenerating]);

  const handleGenerateCompliance = async () => {
    if (!activeChatId || !canGenerateCompliance) return;
    setIsGenerating(true);
    setError(null);
    try {
      const { chatApi } = await import('../../api/chat');
      await chatApi.generateComplianceReport(activeChatId);
      await refreshActiveChat();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate compliance report.');
    } finally {
      setIsGenerating(false);
      setGenerationPhase('');
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setError('Only PDF files are supported currently.');
      return;
    }

    setIsUploading(true);
    setError(null);
    try {
      const doc = await documentApi.uploadDocument(file);
      await attachDocument(doc.id);
      
      const currentChat = chats.find(c => c.id === activeChatId);
      if (currentChat && currentChat.title === 'New Analysis') {
        const title = file.name.replace(/\.pdf$/i, '');
        if (activeChatId) {
          await renameChat(activeChatId, title);
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload document.');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const getStatusIcon = (status?: string) => {
    switch (status?.toUpperCase()) {
      case 'TEXT_EXTRACTED': return <CheckCircle2 className="w-5 h-5 text-emerald-500" />;
      case 'EXTRACTING_TEXT':
      case 'PROCESSING':
      case 'GENERATING_EMBEDDINGS':
      case 'STORING_DOCUMENT':
      case 'EXTRACTING':
      case 'PENDING': return <Loader2 className="w-5 h-5 animate-spin text-accent" />;
      case 'FAILED': return <AlertCircle className="w-5 h-5 text-red-500" />;
      default: return <FileText className="w-5 h-5 text-neutral" />;
    }
  };

  const getStatusText = (status?: string) => {
    switch (status?.toUpperCase()) {
      case 'TEXT_EXTRACTED': return 'Ready';
      case 'EXTRACTING_TEXT': return 'Extracting text...';
      case 'PROCESSING': return 'Processing document...';
      case 'GENERATING_EMBEDDINGS': return 'Generating embeddings...';
      case 'STORING_DOCUMENT': return 'Storing document...';
      case 'PENDING': return 'Pending...';
      case 'FAILED': return 'Failed';
      default: return status ? status.replace(/_/g, ' ').toLowerCase() : 'Unknown';
    }
  };



  return (
    <div className="w-80 border-l border-border bg-surface p-5 hidden md:flex flex-col h-full overflow-y-auto transition-colors">
      <h3 className="font-bold text-primary text-base mb-5">{t("doc.documents")}</h3>
      
      {/* Upload Dropzone */}
      <div 
        className={`border-2 border-dashed rounded-2xl p-6 text-center transition-all duration-300 shrink-0 ${
          isUploading ? 'border-accent bg-accent-light' : 'border-border-strong hover:border-accent hover:bg-accent-light/40 bg-canvas'
        }`}
      >
        <input 
          type="file" 
          ref={fileInputRef} 
          className="hidden" 
          accept="application/pdf"
          onChange={handleUpload}
        />
        
        {isUploading ? (
          <div className="flex flex-col items-center">
            <Loader2 className="w-8 h-8 animate-spin text-accent mb-3" />
            <span className="text-sm font-bold text-primary">{t("chat.uploading")}</span>
          </div>
        ) : (
          <div 
            className="flex flex-col items-center cursor-pointer"
            onClick={() => fileInputRef.current?.click()}
          >
            <div className="w-12 h-12 bg-accent-light rounded-full flex items-center justify-center shadow-soft mb-3 border border-accent/20 transition-colors">
              <UploadCloud className="w-6 h-6 text-accent" />
            </div>
            <span className="text-sm font-bold text-primary mb-1">{t("doc.uploadPdf")}</span>
            <span className="text-xs font-medium text-secondary">{t("doc.dragAndDrop")}</span>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-3.5 bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 text-sm font-semibold rounded-xl border border-red-200 dark:border-red-800 flex items-start gap-2.5 shrink-0 transition-colors">
          <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Active Documents */}
      <div className="mt-8 flex-1 flex flex-col min-h-0">
        <h4 className="eyebrow text-neutral mb-4 shrink-0">{t("doc.documents")}</h4>
        
        {activeDocs.length > 0 ? (
          <div className="flex flex-col gap-3 overflow-y-auto pr-1 pb-4">
            {activeDocs.map(doc => (
              <div key={doc.id} className="bg-canvas p-3.5 rounded-2xl border border-border shadow-soft hover:shadow-[var(--shadow-lift)] hover:-translate-y-0.5 flex items-start gap-3 relative group transition-all duration-300">
                <div className="mt-0.5 shrink-0">
                  {getStatusIcon(doc.extraction_status)}
                </div>
                <div className="flex-1 min-w-0 pr-6">
                  <p className="text-sm font-bold text-primary truncate" title={doc.original_filename}>
                    {doc.original_filename}
                  </p>
                  <div className="flex justify-between items-center mt-1">
                    <p className="text-xs font-medium text-secondary capitalize">
                      {getStatusText(doc.extraction_status)}
                    </p>
                    {['EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(doc.extraction_status?.toUpperCase() || '') && doc.extraction_progress !== undefined && (
                      <span className="text-[10px] font-bold text-accent">{doc.extraction_progress}%</span>
                    )}
                  </div>
                  {['EXTRACTING_TEXT', 'PROCESSING', 'GENERATING_EMBEDDINGS', 'STORING_DOCUMENT'].includes(doc.extraction_status?.toUpperCase() || '') && doc.extraction_progress !== undefined && (
                    <div className="w-full bg-border rounded-full h-1.5 mt-2 overflow-hidden">
                      <div 
                        className="bg-accent h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${doc.extraction_progress}%` }}
                      ></div>
                    </div>
                  )}
                </div>
                <button 
                  onClick={() => detachDocument(doc.id)}
                  className="absolute right-2 top-2 p-1.5 text-neutral hover:text-red-600 dark:hover:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                  title="Remove document"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-sm text-secondary font-medium italic mb-4">{t("doc.noDocuments")}</div>
        )}

        {/* Generate Compliance Button */}
        {!hasComplianceReportInChat && (
        <div className="mt-auto pt-6 border-t border-border shrink-0 transition-colors">
          <button
            onClick={handleGenerateCompliance}
            disabled={isGenerating || !canGenerateCompliance}
            className={`btn-primary w-full py-3 px-4 relative overflow-hidden ${isGenerating ? 'cursor-wait' : ''}`}
          >
            <div className="flex items-center gap-2">
              {isGenerating ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <FileText className="w-5 h-5" />
              )}
              <span>
                {t("compliance.generateReport")}
              </span>
            </div>
            
            {/* Animated generation progress text */}
            {isGenerating && (
              <span className="text-[10px] text-white/80 animate-pulse mt-1 font-bold tracking-widest uppercase">
                {generationPhase}
              </span>
            )}
            
            {/* Animated background bar during generation */}
            {isGenerating && (
              <div className="absolute inset-0 bg-white/10 animate-pulse opacity-50" style={{ animationDuration: '2s' }}></div>
            )}
          </button>
          
          <p className="text-xs text-center font-medium text-secondary mt-3">
            {activeDocs.length > 0 
              ? 'Analyzes the most recently uploaded PDF contract.' 
              : 'Requires a processed PDF employment contract.'}
          </p>
        </div>
        )}
      </div>
    </div>
  );
};

export default DocumentPanel;
