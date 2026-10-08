import React, { useEffect, useState, useRef } from 'react';
import { BookOpen, Upload, Trash2, Loader2, FileText, CheckCircle2, AlertCircle, Clock, RefreshCw, X } from 'lucide-react';
import { adminKbApi, LabourLawPDF, IngestionStatus } from '../../api/adminKb';

export const AdminKBTab: React.FC = () => {
  const [pdfs, setPdfs] = useState<LabourLawPDF[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Upload state
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [duplicateAlerts, setDuplicateAlerts] = useState<any[]>([]);
  
  // Ingestion tracking
  const [ingestionStatus, setIngestionStatus] = useState<IngestionStatus | null>(null);
  const [isDeleting, setIsDeleting] = useState<number | null>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<LabourLawPDF | null>(null);

  const fetchRegistry = async () => {
    setIsLoading(true);
    setError('');
    setDuplicateAlerts([]);
    try {
      const data = await adminKbApi.getKnowledgeBase();
      const pdfList = Object.values(data);
      // Sort by ingested_at desc
      pdfList.sort((a, b) => new Date(b.ingested_at).getTime() - new Date(a.ingested_at).getTime());
      setPdfs(pdfList);
    } catch (err: any) {
      setError('Failed to fetch knowledge base registry.');
    } finally {
      setIsLoading(false);
    }
  };

  const pollStatus = async () => {
    try {
      const status = await adminKbApi.getIngestionStatus();
      setIngestionStatus(status);
      if (status.is_running) {
        setTimeout(pollStatus, 1000);
      } else {
        // If it just finished, refresh the registry
        fetchRegistry();
      }
    } catch (err) {
      console.error('Failed to poll ingestion status', err);
      setTimeout(pollStatus, 2000);
    }
  };

  useEffect(() => {
    fetchRegistry();
    // Check if ingestion is currently running on mount
    adminKbApi.getIngestionStatus().then(status => {
      if (status.is_running) {
        setIngestionStatus(status);
        pollStatus();
      }
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files).filter(f => f.name.toLowerCase().endsWith('.pdf'));
      setSelectedFiles(prev => [...prev, ...newFiles]);
    }
    // Clear input so same file can be selected again if needed
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const removeSelectedFile = (index: number) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
  };

  const handleUploadAndIngest = async () => {
    if (selectedFiles.length === 0) return;
    
    setError('');
    setDuplicateAlerts([]);
    
    try {
      // 1. Upload files
      const uploadRes = await adminKbApi.uploadPDFs(selectedFiles);
      setSelectedFiles([]); // clear selection
      
      const { saved_files, skipped_files } = uploadRes;
      
      if (skipped_files && skipped_files.length > 0) {
        setDuplicateAlerts(skipped_files);
      }
      
      if (saved_files && saved_files.length > 0) {
        // 2. Trigger ingestion
        await adminKbApi.startIngestion();
        
        // 3. Start polling
        pollStatus();
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload and ingest documents.');
    }
  };

  const handleDelete = async () => {
    if (!deleteConfirm) return;
    setIsDeleting(deleteConfirm.document_id);
    try {
      await adminKbApi.deletePDF(deleteConfirm.document_id);
      await fetchRegistry();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete PDF.');
    } finally {
      setIsDeleting(null);
      setDeleteConfirm(null);
    }
  };

  const isIngesting = ingestionStatus?.is_running;
  const progressPercent = ingestionStatus && ingestionStatus.total > 0 
    ? Math.round((ingestionStatus.completed / ingestionStatus.total) * 100) 
    : 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-primary">Employment Law Knowledge Base</h2>
          <p className="text-secondary font-medium text-sm mt-1">Manage official employment law PDFs that power the AI.</p>
        </div>
        <button 
          onClick={fetchRegistry} 
          disabled={isLoading || isIngesting}
          className="flex items-center gap-2 px-4 py-2 bg-surface border border-border-strong shadow-sm rounded-sm text-primary hover:bg-surface-inactive transition-colors disabled:opacity-50 font-bold text-sm"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Refresh
        </button>
      </div>

      {error && (
        <div className="bg-[#FEF2F2] border border-[#FCA5A5] text-[#991B1B] px-4 py-4 rounded-sm shadow-sm mb-6 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <p className="font-medium">{error}</p>
        </div>
      )}

      {duplicateAlerts.length > 0 && (
        <div className="bg-[#EFF6FF] dark:bg-[#1E3A8A]/20 border border-[#BFDBFE] dark:border-[#1E3A8A] text-[#1E40AF] dark:text-[#93C5FD] px-4 py-4 rounded-sm shadow-sm mb-6 flex flex-col gap-2">
          <div className="flex items-start gap-3 font-bold">
            <CheckCircle2 className="w-5 h-5 flex-shrink-0 mt-0.5 text-[#2563EB] dark:text-[#60A5FA]" />
            <p>Already Ingested</p>
          </div>
          <div className="ml-8 text-sm font-medium">
            <p className="mb-2">This PDF already exists in the Employment Law Knowledge Base and has already been extracted.</p>
            <ul className="list-disc pl-4 space-y-1">
              {duplicateAlerts.map((dup, idx) => (
                <li key={idx}>
                  <span className="font-mono font-bold">{dup.filename}</span> - {dup.chunk_count} chunks ({dup.extraction_status})
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* INGESTION PROGRESS UI */}
      {isIngesting && ingestionStatus && (
        <div className="bg-surface border border-accent/20 rounded-sm shadow-sm p-6 mb-8 relative overflow-hidden transition-colors">
          <div className="absolute top-0 left-0 h-1 bg-accent transition-all duration-500 ease-out" style={{ width: `${progressPercent}%` }} />
          <div className="flex items-start justify-between">
            <div>
              <h3 className="text-lg font-bold text-primary flex items-center gap-2">
                <Loader2 className="w-5 h-5 text-accent animate-spin" />
                Ingesting Employment Laws...
              </h3>
              <p className="text-sm font-medium text-secondary mt-1">
                {ingestionStatus.completed} / {ingestionStatus.total} PDFs completed
              </p>
            </div>
            <div className="text-2xl font-bold text-accent">{progressPercent}%</div>
          </div>
          
          <div className="mt-6 bg-canvas rounded-sm p-4 border border-border">
            <div className="flex items-center justify-between text-sm">
              <span className="font-bold text-primary">Current file:</span>
              <span className="text-primary font-mono truncate max-w-sm" title={ingestionStatus.current_file || ''}>
                {ingestionStatus.current_file || 'Starting...'}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm mt-2">
              <span className="font-bold text-primary">Status:</span>
              <span className="font-bold text-accent uppercase tracking-wider text-xs">{ingestionStatus.current_stage || 'Queued'}</span>
            </div>
          </div>
        </div>
      )}

      {/* UPLOAD SECTION */}
      <div className="bg-surface shadow-sm border border-border rounded-sm p-6 mb-8 transition-colors">
        <h3 className="text-lg font-bold text-primary mb-4">Upload New PDFs</h3>
        
        <div className="flex flex-col md:flex-row gap-6">
          <div className="flex-1">
            <input 
              type="file" 
              multiple 
              accept=".pdf" 
              className="hidden" 
              ref={fileInputRef}
              onChange={handleFileSelect}
            />
            <div 
              onClick={() => !isIngesting && fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-sm p-8 text-center transition-colors ${
                isIngesting 
                  ? 'border-border bg-canvas opacity-50 cursor-not-allowed' 
                  : 'border-border-strong hover:border-accent hover:bg-accent/5 cursor-pointer'
              }`}
            >
              <Upload className="w-8 h-8 text-neutral mx-auto mb-3" />
              <p className="text-sm font-bold text-primary">Click to select PDF files</p>
              <p className="text-xs font-medium text-secondary mt-1">Files will be processed for RAG vector search</p>
            </div>
          </div>
          
          <div className="flex-1 flex flex-col">
            <h4 className="text-sm font-bold text-primary mb-2">Selected Files ({selectedFiles.length})</h4>
            <div className="flex-1 bg-canvas rounded-sm border border-border p-2 overflow-y-auto max-h-48 transition-colors">
              {selectedFiles.length === 0 ? (
                <div className="h-full flex items-center justify-center text-sm font-medium text-neutral italic">
                  No files selected
                </div>
              ) : (
                <ul className="space-y-2">
                  {selectedFiles.map((file, idx) => (
                    <li key={idx} className="flex items-center justify-between bg-surface p-2 rounded-sm border border-border-strong text-sm shadow-sm transition-colors">
                      <span className="truncate pr-4 flex-1 font-mono font-medium text-primary" title={file.name}>{file.name}</span>
                      <button 
                        onClick={() => removeSelectedFile(idx)}
                        disabled={isIngesting}
                        className="text-neutral hover:text-[#EF4444] disabled:opacity-50 transition-colors"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            
            <button
              onClick={handleUploadAndIngest}
              disabled={selectedFiles.length === 0 || isIngesting}
              className="mt-4 w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-accent text-white rounded-sm font-bold hover:bg-accent-hover transition-colors disabled:opacity-50 disabled:bg-surface-inactive dark:disabled:text-neutral shadow-sm"
            >
              <BookOpen className="w-4 h-4" />
              Upload / Ingest
            </button>
          </div>
        </div>
      </div>

      {/* REGISTRY TABLE */}
      <div className="bg-surface shadow-sm border border-border rounded-sm overflow-hidden transition-colors">
        <div className="p-4 border-b border-border bg-canvas transition-colors">
          <h3 className="font-bold text-primary flex items-center gap-2">
            <FileText className="w-5 h-5 text-neutral" />
            Current Knowledge Base
          </h3>
        </div>
        
        {isLoading && !isIngesting ? (
           <div className="flex flex-col items-center justify-center p-12">
             <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
             <p className="text-secondary font-medium">Loading registry...</p>
           </div>
        ) : pdfs.length === 0 ? (
          <div className="p-12 text-center font-medium text-secondary">
            No employment law PDFs found in the registry.
          </div>
        ) : (
          <div className="overflow-auto max-h-[600px] border-b border-border">
            <table className="min-w-full divide-y divide-border">
              <thead className="bg-canvas sticky top-0 z-10 shadow-sm transition-colors">
                <tr>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-secondary uppercase tracking-wider">Document Name</th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-secondary uppercase tracking-wider">Status</th>
                  <th scope="col" className="px-6 py-3 text-center text-xs font-bold text-secondary uppercase tracking-wider">Chunks</th>
                  <th scope="col" className="px-6 py-3 text-center text-xs font-bold text-secondary uppercase tracking-wider">Pages</th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-bold text-secondary uppercase tracking-wider">Ingested</th>
                  <th scope="col" className="px-6 py-3 text-right text-xs font-bold text-secondary uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-surface divide-y divide-border transition-colors">
                {pdfs.map((pdf) => (
                  <tr key={pdf.document_id} className="hover:bg-canvas transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-neutral flex-shrink-0" />
                        <span className="text-sm font-bold text-primary font-mono truncate max-w-xs" title={pdf.filename}>
                          {pdf.filename}
                        </span>
                      </div>
                      <div className="text-xs font-medium text-secondary font-mono mt-1" title={pdf.sha256}>
                        ID: {pdf.document_id}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm text-[11px] uppercase tracking-wider font-bold border ${
                        pdf.extraction_status === 'TEXT_EXTRACTED' 
                          ? 'bg-[#F0FDF4] text-[#166534] border-[#BBF7D0] dark:bg-[#14532D]/20 dark:text-[#86EFAC] dark:border-[#14532D]' 
                          : 'bg-[#FFFBEB] text-[#92400E] border-[#FDE68A] dark:bg-[#78350F]/20 dark:text-[#FDE68A] dark:border-[#78350F]'
                      }`}>
                        {pdf.extraction_status === 'TEXT_EXTRACTED' ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Clock className="w-3.5 h-3.5" />}
                        {pdf.extraction_status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-center text-sm font-bold text-primary">
                      {pdf.chunk_count}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-center text-sm font-bold text-primary">
                      {pdf.page_count}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-secondary">
                      {new Date(pdf.ingested_at).toLocaleDateString()} {new Date(pdf.ingested_at).toLocaleTimeString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-bold">
                      <button 
                        onClick={() => setDeleteConfirm(pdf)}
                        disabled={isIngesting || isDeleting === pdf.document_id}
                        className="text-[#EF4444] hover:text-[#DC2626] hover:bg-[#FEF2F2] dark:hover:bg-[#7F1D1D]/30 p-2 rounded-sm transition-colors disabled:opacity-50"
                        title="Delete from knowledge base"
                      >
                        {isDeleting === pdf.document_id ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* DELETE CONFIRMATION MODAL */}
      {deleteConfirm && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-sm shadow-xl w-full max-w-md overflow-hidden border border-border">
            <div className="p-6">
              <div className="w-12 h-12 rounded-sm bg-[#FEF2F2] dark:bg-[#7F1D1D]/30 flex items-center justify-center mb-4 text-[#DC2626]">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-primary mb-2">Delete this employment law?</h3>
              <p className="text-secondary font-medium mb-4 text-sm leading-relaxed">
                You are about to delete <span className="font-mono font-bold text-primary">{deleteConfirm.filename}</span>.
              </p>
              <div className="bg-[#FFFBEB] dark:bg-[#78350F]/20 border-l-4 border-[#F59E0B] p-3 mb-6">
                <p className="text-[#92400E] dark:text-[#FBBF24] text-xs font-bold">
                  This will completely remove it from the knowledge base, including all vectorized chunks in ChromaDB and the physical source file.
                </p>
              </div>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setDeleteConfirm(null)}
                  className="flex-1 px-4 py-2 bg-surface border border-border text-primary rounded-sm hover:bg-canvas transition-colors font-bold text-sm"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDelete}
                  className="flex-1 px-4 py-2 bg-[#DC2626] text-white rounded-sm hover:bg-[#B91C1C] transition-colors font-bold text-sm shadow-sm"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
