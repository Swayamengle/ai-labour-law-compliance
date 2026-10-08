import { apiClient } from './client';

export interface SupportMessage {
  id: number;
  conversation_id: number;
  sender_id: number;
  sender_role: 'USER' | 'ADMIN';
  content: string;
  created_at: string;
  read_at: string | null;
}

export interface SupportConversation {
  id: number;
  user_id: number;
  status: 'OPEN' | 'CLOSED';
  subject: string;
  created_at: string;
  updated_at: string | null;
  last_message_at: string;
  unread_count: number;
  last_message_preview?: string | null;
}

export interface SupportConversationDetail extends SupportConversation {
  messages: SupportMessage[];
}

export interface AdminSupportUser {
  user_id: number;
  full_name: string;
  email: string;
  unread_count: number;
  last_activity_at?: string | null;
}

// User APIs
export const getUserConversations = async (): Promise<SupportConversation[]> => {
  const response = await apiClient.get('/support/conversations');
  return response.data;
};

export const createConversation = async (subject: string, message: string): Promise<SupportConversationDetail> => {
  const response = await apiClient.post('/support/conversations', { subject, message });
  return response.data;
};

export const getConversation = async (id: number): Promise<SupportConversationDetail> => {
  const response = await apiClient.get(`/support/conversations/${id}`);
  return response.data;
};

export const sendUserMessage = async (conversationId: number, content: string): Promise<SupportMessage> => {
  const response = await apiClient.post(`/support/conversations/${conversationId}/messages`, { content });
  return response.data;
};

export const markUserConversationRead = async (conversationId: number): Promise<void> => {
  await apiClient.post(`/support/conversations/${conversationId}/read`);
};

// Admin APIs
export const getAdminUsers = async (): Promise<AdminSupportUser[]> => {
  const response = await apiClient.get('/admin/support/users');
  return response.data;
};

export const getAdminUserConversations = async (userId: number): Promise<SupportConversation[]> => {
  const response = await apiClient.get(`/admin/support/conversations/user/${userId}`);
  return response.data;
};

export const getAdminConversation = async (id: number): Promise<SupportConversationDetail> => {
  const response = await apiClient.get(`/admin/support/conversations/${id}`);
  return response.data;
};

export const sendAdminMessage = async (conversationId: number, content: string): Promise<SupportMessage> => {
  const response = await apiClient.post(`/admin/support/conversations/${conversationId}/messages`, { content });
  return response.data;
};

export const markAdminConversationRead = async (conversationId: number): Promise<void> => {
  await apiClient.post(`/admin/support/conversations/${conversationId}/read`);
};

export const closeConversation = async (conversationId: number): Promise<void> => {
  await apiClient.post(`/admin/support/conversations/${conversationId}/close`);
};

export const deleteConversation = async (conversationId: number): Promise<void> => {
  await apiClient.delete(`/admin/support/conversations/${conversationId}`);
};
