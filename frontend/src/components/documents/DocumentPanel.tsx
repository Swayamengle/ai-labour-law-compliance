import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, FileText, Loader2, CheckCircle2, AlertCircle, Trash2 } from 'lucide-react';
import { useChat } from '../../context/ChatContext';
import { documentApi } from '../../api/document';

const DocumentPanel: React.FC = () => {
  const { activeChatId, activeChatDocuments, attachDocument, detachDocument, refreshActiveChat } = useChat();
  const [isUploading, setIsUploading] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationPhase, setGenerationPhase] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const activeDocs = activeChatDocuments
    .filter(d => d.status === 'ACTIVE')
    .map(d => d.document);

  const hasReadyDocument = activeDocs.some(d => d.extraction_status === 'TEXT_EXTRACTED');

  // Bug 1 Fix: Reset local processing/uploading states when switching chats
  useEffect(() => {
    setIsUploading(false);
    setIsGenerating(false);
    setGenerationPhase('');
    setError(null);
  }, [activeChatId]);

  // Simulated progress phases for better UX
  useEffect(() => {
    let timeoutIds: ReturnType<typeof setTimeout>[] = [];
    if (isGenerating) {
      setGenerationPhase('Initializing engine...');
      timeoutIds.push(setTimeout(() => setGenerationPhase('Loading document context...'), 1500));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Retrieving labour laws...'), 3500));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Comparing contract clauses...'), 6000));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Evaluating compliance...'), 9000));
      timeoutIds.push(setTimeout(() => setGenerationPhase('Finalizing report...'), 12000));
    }
    return () => {
      timeoutIds.forEach(clearTimeout);
    };
  }, [isGenerating]);

  const handleGenerateCompliance = async () => {
    if (!activeChatId || !hasReadyDocument) return;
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
    if (!file || !activeChatId) return;

    if (file.type !== 'application/pdf') {
      setError('Only PDF files are supported currently.');
      return;
    }

    setIsUploading(true);
    setError(null);
    try {
      const doc = await documentApi.uploadDocument(file);
      await attachDocument(doc.id);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload document.');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const getStatusIcon = (status?: string) => {
    switch (status) {
      case 'TEXT_EXTRACTED': return <CheckCircle2 className="w-5 h-5 text-green-500" />;
      case 'EXTRACTING_TEXT':
      case 'PENDING': return <Loader2 className="w-5 h-5 animate-spin text-accent" />;
      case 'FAILED': return <AlertCircle className="w-5 h-5 text-red-500" />;
      default: return <FileText className="w-5 h-5 text-slate-400" />;
    }
  };

  if (!activeChatId) {
    return (
      <div className="w-80 border-l border-slate-200 bg-slate-50 p-4 hidden md:flex flex-col">
        <h3 className="font-semibold text-slate-800 mb-4">Document Context</h3>
        <div className="flex-1 flex items-center justify-center text-center text-slate-400 text-sm">
          Select a chat to view or upload documents.
        </div>
      </div>
    );
  }

  return (
    <div className="w-80 border-l border-slate-200 bg-slate-50 p-4 hidden md:flex flex-col h-full overflow-y-auto">
      <h3 className="font-semibold text-slate-800 mb-6">Document Context</h3>
      
      {/* Upload Dropzone */}
      <div 
        className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors shrink-0 ${
          isUploading ? 'border-accent bg-blue-50' : 'border-slate-300 hover:border-accent hover:bg-white bg-slate-50'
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
            <span className="text-sm font-medium text-slate-700">Uploading Document...</span>
          </div>
        ) : (
          <div 
            className="flex flex-col items-center cursor-pointer"
            onClick={() => fileInputRef.current?.click()}
          >
            <div className="w-12 h-12 bg-white rounded-full flex items-center justify-center shadow-sm mb-3">
              <UploadCloud className="w-6 h-6 text-accent" />
            </div>
            <span className="text-sm font-medium text-slate-700 mb-1">Click to Upload PDF</span>
            <span className="text-xs text-slate-500">Employment Contract or Offer Letter</span>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-3 bg-red-50 text-red-600 text-sm rounded-lg border border-red-100 flex items-start gap-2 shrink-0">
          <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Active Documents */}
      <div className="mt-8 flex-1 flex flex-col min-h-0">
        <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-3 shrink-0">Attached Documents</h4>
        
        {activeDocs.length > 0 ? (
          <div className="flex flex-col gap-3 overflow-y-auto pr-1 pb-4">
            {activeDocs.map(doc => (
              <div key={doc.id} className="bg-white p-3 rounded-lg border border-slate-200 shadow-sm flex items-start gap-3 relative group">
                <div className="mt-1 shrink-0">
                  {getStatusIcon(doc.extraction_status)}
                </div>
                <div className="flex-1 min-w-0 pr-6">
                  <p className="text-sm font-medium text-slate-800 truncate" title={doc.original_filename}>
                    {doc.original_filename}
                  </p>
                  <p className="text-xs text-slate-500 capitalize mt-0.5">
                    {doc.extraction_status.replace('_', ' ').toLowerCase()}
                  </p>
                </div>
                <button 
                  onClick={() => detachDocument(doc.id)}
                  className="absolute right-2 top-2 p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-md transition-colors opacity-0 group-hover:opacity-100"
                  title="Remove document"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-sm text-slate-500 italic mb-4">No documents attached to this chat.</div>
        )}

        {/* Generate Compliance Button */}
        <div className="mt-auto pt-4 border-t border-slate-200 shrink-0">
          <button
            onClick={handleGenerateCompliance}
            disabled={isGenerating || !hasReadyDocument}
            className={`w-full py-3 px-4 rounded-lg font-medium flex flex-col items-center justify-center gap-1 transition-all relative overflow-hidden ${
              !hasReadyDocument
                ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
                : isGenerating
                ? 'bg-accent text-white cursor-wait'
                : 'bg-accent hover:bg-accent-hover text-white shadow-sm hover:shadow-md'
            }`}
          >
            <div className="flex items-center gap-2">
              {isGenerating ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (activeDocs.length > 0 && !hasReadyDocument) ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <FileText className="w-5 h-5" />
              )}
              <span>
                {(activeDocs.length > 0 && !hasReadyDocument) ? 'Processing Document...' : 'Generate Compliance Analysis'}
              </span>
            </div>
            
            {/* Animated generation progress text */}
            {isGenerating && (
              <span className="text-xs text-blue-100 animate-pulse mt-1 font-normal">
                ⚙ {generationPhase}
              </span>
            )}
            
            {/* Animated background bar during generation */}
            {isGenerating && (
              <div className="absolute inset-0 bg-white/20 animate-pulse opacity-50" style={{ animationDuration: '2s' }}></div>
            )}
          </button>
          
          <p className="text-xs text-center text-slate-500 mt-3">
            {activeDocs.length > 0 
              ? 'Analyzes the most recently uploaded contract.' 
              : 'Requires a processed employment contract.'}
          </p>
        </div>
      </div>
    </div>
  );
};

export default DocumentPanel;
