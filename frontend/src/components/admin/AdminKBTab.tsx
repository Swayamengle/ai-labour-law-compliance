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
    <div className="animate-fade-up">
      <div className="flex items-center justify-between mb-6 gap-4">
        <div>
          <h2 className="text-2xl font-bold text-primary tracking-tight">Employment Law Knowledge Base</h2>
          <p className="text-secondary font-medium text-sm mt-1">Manage official employment law PDFs that power the AI.</p>
        </div>
        <button 
          onClick={fetchRegistry} 
          disabled={isLoading || isIngesting}
          className="btn-secondary px-4 py-2 text-sm disabled:opacity-50 shrink-0"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Refresh
        </button>
      </div>

      {error && (
        <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 px-4 py-4 rounded-xl shadow-soft mb-6 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <p className="font-medium text-sm">{error}</p>
        </div>
      )}

      {duplicateAlerts.length > 0 && (
        <div className="bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-blue-800 dark:text-blue-300 px-4 py-4 rounded-xl shadow-soft mb-6 flex flex-col gap-2">
          <div className="flex items-start gap-3 font-bold text-sm">
            <CheckCircle2 className="w-5 h-5 flex-shrink-0 mt-0.5 text-blue-600 dark:text-blue-400" />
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
        <div className="card p-6 mb-8 relative overflow-hidden transition-colors">
          <div className="absolute top-0 left-0 h-1 bg-accent transition-all duration-500 ease-out rounded-r-full" style={{ width: `${progressPercent}%` }} />
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="text-lg font-bold text-primary flex items-center gap-2.5 tracking-tight">
                <Loader2 className="w-5 h-5 text-accent animate-spin" />
                Ingesting Employment Laws...
              </h3>
              <p className="text-sm font-medium text-secondary mt-1">
                {ingestionStatus.completed} / {ingestionStatus.total} PDFs completed
              </p>
            </div>
            <div className="text-2xl font-extrabold text-accent tracking-tight">{progressPercent}%</div>
          </div>
          
          <div className="mt-6 bg-canvas rounded-xl p-4 border border-border">
            <div className="flex items-center justify-between text-sm gap-3">
              <span className="font-bold text-primary shrink-0">Current file:</span>
              <span className="text-secondary font-mono truncate max-w-sm" title={ingestionStatus.current_file || ''}>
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
      <div className="card p-6 mb-8 transition-colors">
        <h3 className="text-lg font-bold text-primary mb-4 tracking-tight">Upload New PDFs</h3>
        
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
              className={`border-2 border-dashed rounded-2xl p-8 text-center transition-all duration-300 ${
                isIngesting 
                  ? 'border-border bg-canvas opacity-50 cursor-not-allowed' 
                  : 'border-border-strong hover:border-accent hover:bg-accent-light/40 cursor-pointer'
              }`}
            >
              <div className="w-12 h-12 rounded-full bg-accent-light flex items-center justify-center mx-auto mb-3">
                <Upload className="w-6 h-6 text-accent" />
              </div>
              <p className="text-sm font-bold text-primary">Click to select PDF files</p>
              <p className="text-xs font-medium text-secondary mt-1">Files will be processed for RAG vector search</p>
            </div>
          </div>
          
          <div className="flex-1 flex flex-col">
            <h4 className="text-sm font-bold text-primary mb-2">Selected Files ({selectedFiles.length})</h4>
            <div className="flex-1 bg-canvas rounded-xl border border-border p-2 overflow-y-auto max-h-48 transition-colors">
              {selectedFiles.length === 0 ? (
                <div className="h-full min-h-[80px] flex items-center justify-center text-sm font-medium text-neutral italic">
                  No files selected
                </div>
              ) : (
                <ul className="space-y-2">
                  {selectedFiles.map((file, idx) => (
                    <li key={idx} className="flex items-center justify-between bg-surface p-2.5 rounded-xl border border-border text-sm shadow-soft transition-colors">
                      <span className="truncate pr-4 flex-1 font-mono font-medium text-primary text-xs" title={file.name}>{file.name}</span>
                      <button 
                        onClick={() => removeSelectedFile(idx)}
                        disabled={isIngesting}
                        className="text-neutral hover:text-red-600 dark:hover:text-red-400 disabled:opacity-50 transition-colors p-1 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/40"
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
              className="btn-primary mt-4 w-full px-4 py-2.5 text-sm"
            >
              <BookOpen className="w-4 h-4" />
              Upload / Ingest
            </button>
          </div>
        </div>
      </div>

      {/* REGISTRY TABLE */}
      <div className="card overflow-hidden transition-colors">
        <div className="p-4 border-b border-border bg-canvas transition-colors">
          <h3 className="font-bold text-primary flex items-center gap-2.5">
            <div className="p-1.5 rounded-lg bg-accent-light">
              <FileText className="w-4 h-4 text-accent" />
            </div>
            Current Knowledge Base
          </h3>
        </div>
        
        {isLoading && !isIngesting ? (
           <div className="flex flex-col items-center justify-center p-12">
             <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
             <p className="text-secondary font-medium text-sm">Loading registry...</p>
           </div>
        ) : pdfs.length === 0 ? (
          <div className="p-12 text-center">
            <div className="w-12 h-12 rounded-full bg-surface-inactive flex items-center justify-center mx-auto mb-3">
              <FileText className="w-6 h-6 text-neutral" />
            </div>
            <p className="font-medium text-secondary text-sm">No employment law PDFs found in the registry.</p>
          </div>
        ) : (
          <div className="overflow-auto max-h-[600px]">
            <table className="min-w-full divide-y divide-border">
              <thead className="bg-canvas sticky top-0 z-10 shadow-sm transition-colors">
                <tr>
                  <th scope="col" className="px-6 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">Document Name</th>
                  <th scope="col" className="px-6 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">Status</th>
                  <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">Chunks</th>
                  <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">Pages</th>
                  <th scope="col" className="px-6 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">Ingested</th>
                  <th scope="col" className="px-6 py-3 text-right text-[11px] font-bold text-secondary uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-surface divide-y divide-border transition-colors">
                {pdfs.map((pdf) => (
                  <tr key={pdf.document_id} className="hover:bg-canvas transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2.5">
                        <FileText className="w-4 h-4 text-neutral flex-shrink-0" />
                        <span className="text-sm font-bold text-primary font-mono truncate max-w-xs" title={pdf.filename}>
                          {pdf.filename}
                        </span>
                      </div>
                      <div className="text-xs font-medium text-neutral font-mono mt-1" title={pdf.sha256}>
                        ID: {pdf.document_id}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] uppercase tracking-wider font-bold border ${
                        pdf.extraction_status === 'TEXT_EXTRACTED' 
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800' 
                          : 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800'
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
                        className="text-red-600 dark:text-red-400 hover:text-red-700 dark:hover:text-red-300 hover:bg-red-50 dark:hover:bg-red-950/40 p-2 rounded-lg transition-colors disabled:opacity-50"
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
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md overflow-hidden border border-border animate-fade-up">
            <div className="p-6">
              <div className="w-12 h-12 rounded-2xl bg-red-50 dark:bg-red-950/40 flex items-center justify-center mb-4 text-red-600 dark:text-red-400">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-primary mb-2 tracking-tight">Delete this employment law?</h3>
              <p className="text-secondary font-medium mb-4 text-sm leading-relaxed">
                You are about to delete <span className="font-mono font-bold text-primary">{deleteConfirm.filename}</span>.
              </p>
              <div className="bg-amber-50 dark:bg-amber-950/30 border-l-4 border-amber-400 dark:border-amber-600 p-3.5 mb-6 rounded-r-xl">
                <p className="text-amber-800 dark:text-amber-300 text-xs font-semibold leading-relaxed">
                  This will completely remove it from the knowledge base, including all vectorized chunks in ChromaDB and the physical source file.
                </p>
              </div>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setDeleteConfirm(null)}
                  className="btn-secondary flex-1 px-4 py-2 text-sm"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDelete}
                  className="flex-1 px-4 py-2 bg-red-600 text-white rounded-xl hover:bg-red-700 transition-colors font-bold text-sm shadow-sm"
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
