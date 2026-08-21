import { apiClient } from './client';
import { Chat, ChatWithMessages, Message } from '../types';

export const chatApi = {
  listChats: async ():Promise<Chat[]> => {
    const response = await apiClient.get<Chat[]>('/chats');
    return response.data;
  },
  
  createChat: async (title?: string):Promise<Chat> => {
    const response = await apiClient.post<Chat>('/chats', { title });
    return response.data;
  },
  
  getChat: async (chatId: number):Promise<ChatWithMessages> => {
    const response = await apiClient.get<ChatWithMessages>(`/chats/${chatId}`);
    return response.data;
  },
  
  deleteChat: async (chatId: number):Promise<{message: string, chat_id: number}> => {
    const response = await apiClient.delete<{message: string, chat_id: number}>(`/chats/${chatId}`);
    return response.data;
  },
  
  renameChat: async (chatId: number, title: string):Promise<Chat> => {
    const response = await apiClient.patch<Chat>(`/chats/${chatId}`, { title });
    return response.data;
  },
  
  sendMessage: async (chatId: number, message: string):Promise<Message> => {
    const response = await apiClient.post<Message>(`/chats/${chatId}/messages`, { message });
    return response.data;
  },
  
  generateComplianceReport: async (chatId: number):Promise<Message> => {
    const response = await apiClient.post<Message>(`/chats/${chatId}/messages/compliance-report`);
    return response.data;
  },
  
  downloadPdf: (chatId: number, messageId: number) => {
    // For download links, we can either use fetch with auth headers and create a blob URL,
    // or pass the token in a query string if the backend supports it.
    // Assuming we fetch as blob:
    return apiClient.get(`/chats/${chatId}/messages/${messageId}/pdf`, {
      responseType: 'blob',
    });
  }
};
