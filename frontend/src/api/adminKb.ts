import { apiClient } from './client';

export interface LabourLawPDF {
  filename: string;
  chunk_count: number;
  document_id: number;
  extraction_status: string;
  ingested_at: string;
  page_count: number;
  sha256: string;
}

export interface IngestionStatus {
  is_running: boolean;
  total: number;
  completed: number;
  remaining: number;
  current_file: string | null;
  current_stage: string | null;
  results: any[];
}

export interface LegalRepository {
  id: number;
  repo_key: string;
  name: string;
  base_url: string;
  organization: string;
  jurisdiction: string;
  jurisdiction_region?: string | null;
  source_category: string;
  description?: string | null;
  is_enabled: boolean;
  verification_status: string;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  last_verified_at?: string | null;
  document_count: number;
}

export interface LegalRepositoryCreate {
  name: string;
  base_url: string;
  organization: string;
  jurisdiction: string;
  jurisdiction_region?: string | null;
  source_category: string;
  description?: string | null;
  is_enabled?: boolean;
}

export interface LegalRepositoryUpdate {
  name?: string;
  base_url?: string;
  organization?: string;
  jurisdiction?: string;
  jurisdiction_region?: string | null;
  source_category?: string;
  description?: string | null;
  is_enabled?: boolean;
}

export interface LegalSource {
  id: number;
  source_url?: string | null;
  source_name: string;
  source_type?: 'OFFICIAL_WEB' | 'DIRECT_PDF' | 'BUNDLED' | string;
  resolved_url?: string | null;
  source_verification_status?: string | null;
  local_document_ref?: string | null;
  document_title: string;
  jurisdiction: string;
  document_type: string;
  publication_date?: string | null;
  effective_date?: string | null;
  content_hash: string;
  file_path?: string | null;
  extracted_text_path?: string | null;
  version: number;
  previous_version_id?: number | null;
  repository_id?: number | null;
  processing_status: 'DISCOVERED' | 'DOWNLOAD_FAILED' | 'DOWNLOADED' | 'EXTRACTION_FAILED' | 'EXTRACTED' | 'INDEXED' | 'FAILED' | string;
  legal_review_status: 'PENDING_REVIEW' | 'APPROVED' | 'REJECTED' | string;
  indexing_status?: 'NOT_INDEXED' | 'INDEXED' | 'INDEX_FAILED' | string;
  error_message?: string | null;
  page_count: number;
  chunk_count: number;
  chroma_doc_id?: number | null;
  is_active: boolean;
  can_view_document?: boolean;
  can_open_source?: boolean;
  http_status?: number | null;
  failure_category?: string | null;
  download_attempts?: number;
  last_attempted_at?: string | null;
  alternative_source_url?: string | null;
  gazette_notification_number?: string | null;
  issuing_authority?: string | null;
  upload_reason?: string | null;
  retrieval_date: string;
  reviewed_at?: string | null;
  created_at?: string | null;
}

export interface LegalCoverageRequirement {
  id: number;
  compliance_topic: string;
  title: string;
  instrument_type: string;
  jurisdiction: string;
  region_state?: string | null;
  issuing_authority: string;
  statutory_reference?: string | null;
  is_mandatory: boolean;
  description?: string | null;
  status: 'REQUIRED_MISSING' | 'DOWNLOAD_FAILED' | 'PENDING_REVIEW' | 'APPROVED_INDEXED' | 'OUTDATED' | 'REJECTED' | 'AWAITING_VERIFICATION' | string;
  matched_source_id?: number | null;
  matched_document_title?: string | null;
}

export interface CoverageOverview {
  total_requirements: number;
  covered_count: number;
  pending_review_count: number;
  download_failed_count: number;
  missing_gaps_count: number;
  coverage_percentage: number;
  topics: Record<string, LegalCoverageRequirement[]>;
}

export interface MaintenanceJobLog {
  id: number;
  job_type: string;
  status: string;
  triggered_by: string;
  started_at: string;
  finished_at?: string | null;
  items_checked: number;
  items_recovered: number;
  items_failed: number;
  error_summary?: string | null;
  details_json?: string | null;
}

export interface ApprovedOfficialSource {
  id: string;
  repo_id?: number;
  name: string;
  authority: string;
  base_url: string;
  jurisdiction: string;
  jurisdiction_region?: string | null;
  document_category: string;
  description: string;
  seed_count: number;
  is_enabled?: boolean;
  verification_status?: string;
  is_archived?: boolean;
}

export interface DiscoveryStatus {
  is_running: boolean;
  last_run?: string | null;
  current_source?: string | null;
  statistics: {
    total_checked?: number;
    new?: number;
    updated?: number;
    skipped?: number;
    failed?: number;
  };
  results: any[];
  error?: string | null;
}

export interface ReconcileResponse {
  status: string;
  message?: string;
  active_sources_count: number;
  verified_active: number;
  failed_indexing_count: number;
  reconciled_inconsistencies: number;
  inconsistencies: any[];
}

export const adminKbApi = {
  // --- Official Repositories Management ---
  getRepositories: async (includeArchived: boolean = false): Promise<LegalRepository[]> => {
    const response = await apiClient.get('/admin/knowledge-base/repositories', {
      params: { include_archived: includeArchived },
    });
    return response.data;
  },

  createRepository: async (data: LegalRepositoryCreate): Promise<LegalRepository> => {
    const response = await apiClient.post('/admin/knowledge-base/repositories', data);
    return response.data;
  },

  getRepository: async (repoId: number): Promise<LegalRepository> => {
    const response = await apiClient.get(`/admin/knowledge-base/repositories/${repoId}`);
    return response.data;
  },

  updateRepository: async (repoId: number, data: LegalRepositoryUpdate): Promise<LegalRepository> => {
    const response = await apiClient.put(`/admin/knowledge-base/repositories/${repoId}`, data);
    return response.data;
  },

  toggleRepositoryStatus: async (repoId: number, isEnabled: boolean): Promise<LegalRepository> => {
    const response = await apiClient.patch(`/admin/knowledge-base/repositories/${repoId}/status`, {
      is_enabled: isEnabled,
    });
    return response.data;
  },

  archiveRepository: async (repoId: number): Promise<{ message: string; repository: LegalRepository }> => {
    const response = await apiClient.delete(`/admin/knowledge-base/repositories/${repoId}`);
    return response.data;
  },

  verifyRepository: async (repoId: number): Promise<{ verified: boolean; message: string; repository: LegalRepository }> => {
    const response = await apiClient.post(`/admin/knowledge-base/repositories/${repoId}/verify`);
    return response.data;
  },

  // --- Automated Legal Knowledge Ingestion ---
  getOfficialSources: async (): Promise<ApprovedOfficialSource[]> => {
    const response = await apiClient.get('/admin/knowledge-base/official-sources');
    return response.data;
  },

  startDiscovery: async (sourceIds?: string[]): Promise<{ message: string }> => {
    const response = await apiClient.post('/admin/knowledge-base/discover', { source_ids: sourceIds });
    return response.data;
  },

  getDiscoveryStatus: async (): Promise<DiscoveryStatus> => {
    const response = await apiClient.get('/admin/knowledge-base/discover/status');
    return response.data;
  },

  getSources: async (params?: {
    jurisdiction?: string;
    document_type?: string;
    legal_review_status?: string;
    processing_status?: string;
    indexing_status?: string;
    is_active?: boolean;
    search?: string;
  }): Promise<LegalSource[]> => {
    const response = await apiClient.get('/admin/knowledge-base/sources', { params });
    return response.data;
  },

  getSourceDetail: async (sourceId: number): Promise<{ source: LegalSource; version_history: any[] }> => {
    const response = await apiClient.get(`/admin/knowledge-base/sources/${sourceId}`);
    return response.data;
  },

  approveSource: async (sourceId: number): Promise<any> => {
    const response = await apiClient.post(`/admin/knowledge-base/sources/${sourceId}/approve`);
    return response.data;
  },

  rejectSource: async (sourceId: number, reason?: string): Promise<any> => {
    const response = await apiClient.post(`/admin/knowledge-base/sources/${sourceId}/reject`, { reason });
    return response.data;
  },

  deleteSource: async (sourceId: number): Promise<any> => {
    const response = await apiClient.delete(`/admin/knowledge-base/sources/${sourceId}`);
    return response.data;
  },

  retryDownloadSource: async (sourceId: number): Promise<any> => {
    const response = await apiClient.post(`/admin/knowledge-base/sources/${sourceId}/retry-download`);
    return response.data;
  },

  recoverSource: async (sourceId: number): Promise<{ message: string; source: LegalSource }> => {
    const response = await apiClient.post(`/admin/knowledge-base/sources/${sourceId}/recover`);
    return response.data;
  },

  uploadManualLegalDocument: async (data: {
    file: File;
    document_title: string;
    authority?: string;
    jurisdiction: string;
    jurisdiction_region?: string;
    document_type: string;
    source_url?: string;
    publication_date?: string;
    effective_date?: string;
    gazette_notification_number?: string;
    upload_reason?: string;
  }): Promise<LegalSource> => {
    const formData = new FormData();
    formData.append('file', data.file);
    formData.append('document_title', data.document_title);
    if (data.authority) formData.append('authority', data.authority);
    formData.append('jurisdiction', data.jurisdiction);
    if (data.jurisdiction_region) formData.append('jurisdiction_region', data.jurisdiction_region);
    formData.append('document_type', data.document_type);
    if (data.source_url) formData.append('source_url', data.source_url);
    if (data.publication_date) formData.append('publication_date', data.publication_date);
    if (data.effective_date) formData.append('effective_date', data.effective_date);
    if (data.gazette_notification_number) formData.append('gazette_notification_number', data.gazette_notification_number);
    if (data.upload_reason) formData.append('upload_reason', data.upload_reason);

    const response = await apiClient.post('/admin/knowledge-base/sources/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getCoverageOverview: async (): Promise<CoverageOverview> => {
    const response = await apiClient.get('/admin/knowledge-base/coverage');
    return response.data;
  },

  triggerMaintenance: async (): Promise<MaintenanceJobLog> => {
    const response = await apiClient.post('/admin/knowledge-base/maintenance/run');
    return response.data;
  },

  getMaintenanceHistory: async (): Promise<MaintenanceJobLog[]> => {
    const response = await apiClient.get('/admin/knowledge-base/maintenance/status');
    return response.data;
  },

  // --- Vector Index & Reconciliation ---
  getActiveIndex: async (): Promise<LegalSource[]> => {
    const response = await apiClient.get('/admin/knowledge-base/active-index');
    return response.data;
  },

  retryIndexSource: async (sourceId: number): Promise<any> => {
    const response = await apiClient.post(`/admin/knowledge-base/sources/${sourceId}/retry-index`);
    return response.data;
  },

  reconcileIndex: async (): Promise<ReconcileResponse> => {
    const response = await apiClient.post('/admin/knowledge-base/reconcile');
    return response.data;
  },

  // --- Secure Document Access Helpers ---
  getDocumentViewUrl: (sourceId: number): string => {
    return `/api/admin/knowledge-base/documents/${sourceId}/view`;
  },

  getDocumentDownloadUrl: (sourceId: number): string => {
    return `/api/admin/knowledge-base/documents/${sourceId}/download`;
  },

  viewDocumentBlob: async (sourceId: number): Promise<void> => {
    const response = await apiClient.get(`/admin/knowledge-base/documents/${sourceId}/view`, {
      responseType: 'blob',
    });
    const blob = new Blob([response.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    window.open(url, '_blank');
    setTimeout(() => window.URL.revokeObjectURL(url), 60000);
  },

  downloadDocumentBlob: async (sourceId: number, fallbackFilename: string = 'document.pdf'): Promise<void> => {
    const response = await apiClient.get(`/admin/knowledge-base/documents/${sourceId}/download`, {
      responseType: 'blob',
    });
    const blob = new Blob([response.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = fallbackFilename.endsWith('.pdf') ? fallbackFilename : `${fallbackFilename}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(() => window.URL.revokeObjectURL(url), 10000);
  },

  // --- Legacy / Direct Upload Ingestion (Preserved) ---
  getKnowledgeBase: async (): Promise<Record<string, LabourLawPDF>> => {
    const response = await apiClient.get('/admin/knowledge-base');
    return response.data;
  },

  uploadPDFs: async (files: File[]): Promise<{ message: string; saved_files: string[]; skipped_files: any[] }> => {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });
    
    const response = await apiClient.post('/admin/knowledge-base/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  startIngestion: async (): Promise<{ message: string }> => {
    const response = await apiClient.post('/admin/knowledge-base/ingest');
    return response.data;
  },

  getIngestionStatus: async (): Promise<IngestionStatus> => {
    const response = await apiClient.get('/admin/knowledge-base/ingest/status');
    return response.data;
  },

  deletePDF: async (documentId: number): Promise<any> => {
    const response = await apiClient.delete(`/admin/knowledge-base/${documentId}`);
    return response.data;
  },
};

