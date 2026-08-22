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

export const adminKbApi = {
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
