import { apiClient } from './client';
import { Document, ChatDocument } from '../types';

export const documentApi = {
  uploadDocument: async (file: File):Promise<Document> => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await apiClient.post<Document>('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
  
  getDocument: async (documentId: number):Promise<Document> => {
    const response = await apiClient.get<Document>(`/documents/${documentId}`);
    return response.data;
  },
  
  attachDocumentToChat: async (chatId: number, documentId: number):Promise<ChatDocument> => {
    const response = await apiClient.post<ChatDocument>(`/chats/${chatId}/documents`, {
      document_id: documentId,
    });
    return response.data;
  },
  
  getActiveDocumentForChat: async (chatId: number):Promise<ChatDocument[]> => {
    const response = await apiClient.get<ChatDocument[]>(`/chats/${chatId}/documents`);
    return response.data; // Assuming this returns a list of ChatDocuments for the chat
  },
  
  detachDocumentFromChat: async (chatId: number, documentId: number):Promise<void> => {
    await apiClient.delete(`/chats/${chatId}/documents/${documentId}`);
  }
};
