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
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Labour Law Knowledge Base</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Manage official labour law PDFs that power the AI.</p>
        </div>
        <button 
          onClick={fetchRegistry} 
          disabled={isLoading || isIngesting}
          className="flex items-center gap-2 px-4 py-2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm rounded-md text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors disabled:opacity-50"
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
          Refresh
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-4 rounded-lg shadow-sm mb-6 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <p>{error}</p>
        </div>
      )}

      {duplicateAlerts.length > 0 && (
        <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 text-blue-800 dark:text-blue-300 px-4 py-4 rounded-lg shadow-sm mb-6 flex flex-col gap-2">
          <div className="flex items-start gap-3 font-semibold">
            <CheckCircle2 className="w-5 h-5 flex-shrink-0 mt-0.5 text-blue-600 dark:text-blue-400" />
            <p>Already Ingested</p>
          </div>
          <div className="ml-8 text-sm">
            <p className="mb-2">This PDF already exists in the Labour Law Knowledge Base and has already been extracted.</p>
            <ul className="list-disc pl-4 space-y-1">
              {duplicateAlerts.map((dup, idx) => (
                <li key={idx}>
                  <span className="font-mono">{dup.filename}</span> - {dup.chunk_count} chunks ({dup.extraction_status})
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* INGESTION PROGRESS UI */}
      {isIngesting && ingestionStatus && (
        <div className="bg-white dark:bg-slate-800 border border-accent/20 rounded-lg shadow-sm p-6 mb-8 relative overflow-hidden">
          <div className="absolute top-0 left-0 h-1 bg-accent transition-all duration-500 ease-out" style={{ width: `${progressPercent}%` }} />
          <div className="flex items-start justify-between">
            <div>
              <h3 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center gap-2">
                <Loader2 className="w-5 h-5 text-accent animate-spin" />
                Ingesting Labour Laws...
              </h3>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                {ingestionStatus.completed} / {ingestionStatus.total} PDFs completed
              </p>
            </div>
            <div className="text-2xl font-bold text-accent">{progressPercent}%</div>
          </div>
          
          <div className="mt-6 bg-slate-50 dark:bg-slate-900/50 rounded p-4 border border-slate-100 dark:border-slate-700">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium text-slate-700 dark:text-slate-300">Current file:</span>
              <span className="text-slate-900 dark:text-white font-mono truncate max-w-sm" title={ingestionStatus.current_file || ''}>
                {ingestionStatus.current_file || 'Starting...'}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm mt-2">
              <span className="font-medium text-slate-700 dark:text-slate-300">Status:</span>
              <span className="text-accent">{ingestionStatus.current_stage || 'Queued'}</span>
            </div>
          </div>
        </div>
      )}

      {/* UPLOAD SECTION */}
      <div className="bg-white dark:bg-slate-800 shadow-sm border border-slate-200 dark:border-slate-700 rounded-lg p-6 mb-8">
        <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-4">Upload New PDFs</h3>
        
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
              className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                isIngesting 
                  ? 'border-slate-200 bg-slate-50 opacity-50 cursor-not-allowed' 
                  : 'border-slate-300 hover:border-accent hover:bg-accent/5 cursor-pointer dark:border-slate-600 dark:hover:border-accent dark:hover:bg-accent/10'
              }`}
            >
              <Upload className="w-8 h-8 text-slate-400 mx-auto mb-3" />
              <p className="text-sm font-medium text-slate-700 dark:text-slate-300">Click to select PDF files</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Files will be processed for RAG vector search</p>
            </div>
          </div>
          
          <div className="flex-1 flex flex-col">
            <h4 className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Selected Files ({selectedFiles.length})</h4>
            <div className="flex-1 bg-slate-50 dark:bg-slate-900/50 rounded-lg border border-slate-200 dark:border-slate-700 p-2 overflow-y-auto max-h-48">
              {selectedFiles.length === 0 ? (
                <div className="h-full flex items-center justify-center text-sm text-slate-400 italic">
                  No files selected
                </div>
              ) : (
                <ul className="space-y-2">
                  {selectedFiles.map((file, idx) => (
                    <li key={idx} className="flex items-center justify-between bg-white dark:bg-slate-800 p-2 rounded border border-slate-100 dark:border-slate-700 text-sm shadow-sm">
                      <span className="truncate pr-4 flex-1 font-mono text-slate-700 dark:text-slate-300" title={file.name}>{file.name}</span>
                      <button 
                        onClick={() => removeSelectedFile(idx)}
                        disabled={isIngesting}
                        className="text-slate-400 hover:text-red-500 disabled:opacity-50"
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
              className="mt-4 w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-accent text-white rounded-lg hover:bg-accent-hover transition-colors disabled:opacity-50 disabled:bg-slate-300 dark:disabled:bg-slate-700 shadow-sm"
            >
              <BookOpen className="w-4 h-4" />
              Upload / Ingest
            </button>
          </div>
        </div>
      </div>

      {/* REGISTRY TABLE */}
      <div className="bg-white dark:bg-slate-800 shadow-sm border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden">
        <div className="p-4 border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900">
          <h3 className="font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
            <FileText className="w-5 h-5 text-slate-500" />
            Current Knowledge Base
          </h3>
        </div>
        
        {isLoading && !isIngesting ? (
           <div className="flex flex-col items-center justify-center p-12">
             <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
             <p className="text-slate-500">Loading registry...</p>
           </div>
        ) : pdfs.length === 0 ? (
          <div className="p-12 text-center text-slate-500">
            No labour law PDFs found in the registry.
          </div>
        ) : (
          <div className="overflow-auto max-h-[600px] border-b border-slate-200 dark:border-slate-700">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-700">
              <thead className="bg-slate-100 dark:bg-slate-900 sticky top-0 z-10 shadow-sm">
                <tr>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Document Name</th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Status</th>
                  <th scope="col" className="px-6 py-3 text-center text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Chunks</th>
                  <th scope="col" className="px-6 py-3 text-center text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Pages</th>
                  <th scope="col" className="px-6 py-3 text-left text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Ingested</th>
                  <th scope="col" className="px-6 py-3 text-right text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-white dark:bg-slate-800 divide-y divide-slate-200 dark:divide-slate-700">
                {pdfs.map((pdf) => (
                  <tr key={pdf.document_id} className="hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-slate-400 flex-shrink-0" />
                        <span className="text-sm font-medium text-slate-900 dark:text-white font-mono truncate max-w-xs" title={pdf.filename}>
                          {pdf.filename}
                        </span>
                      </div>
                      <div className="text-xs text-slate-400 font-mono mt-1" title={pdf.sha256}>
                        ID: {pdf.document_id}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                        pdf.extraction_status === 'TEXT_EXTRACTED' 
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-900/20 dark:text-emerald-400 dark:border-emerald-800' 
                          : 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-900/20 dark:text-amber-400 dark:border-amber-800'
                      }`}>
                        {pdf.extraction_status === 'TEXT_EXTRACTED' ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Clock className="w-3.5 h-3.5" />}
                        {pdf.extraction_status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-center text-sm font-medium text-slate-700 dark:text-slate-300">
                      {pdf.chunk_count}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-center text-sm font-medium text-slate-700 dark:text-slate-300">
                      {pdf.page_count}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500 dark:text-slate-400">
                      {new Date(pdf.ingested_at).toLocaleDateString()} {new Date(pdf.ingested_at).toLocaleTimeString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <button 
                        onClick={() => setDeleteConfirm(pdf)}
                        disabled={isIngesting || isDeleting === pdf.document_id}
                        className="text-red-500 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-900/30 p-2 rounded-md transition-colors disabled:opacity-50"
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
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-in fade-in duration-200">
          <div className="bg-white dark:bg-slate-900 rounded-xl shadow-xl w-full max-w-md overflow-hidden animate-in zoom-in-95 duration-200 border border-slate-200 dark:border-slate-800">
            <div className="p-6">
              <div className="w-12 h-12 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center mb-4 text-red-600 dark:text-red-500">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-2">Delete this labour law?</h3>
              <p className="text-slate-600 dark:text-slate-400 mb-4 text-sm leading-relaxed">
                You are about to delete <span className="font-mono font-medium text-slate-800 dark:text-slate-300">{deleteConfirm.filename}</span>.
              </p>
              <div className="bg-amber-50 dark:bg-amber-900/20 border-l-4 border-amber-500 p-3 mb-6">
                <p className="text-amber-800 dark:text-amber-400 text-xs font-medium">
                  This will completely remove it from the knowledge base, including all vectorized chunks in ChromaDB and the physical source file.
                </p>
              </div>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setDeleteConfirm(null)}
                  className="flex-1 px-4 py-2 bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors font-medium"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDelete}
                  className="flex-1 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors font-medium shadow-sm"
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
