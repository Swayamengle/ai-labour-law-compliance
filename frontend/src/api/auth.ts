import { apiClient } from './client';
import { User } from '../types';

export const authApi = {
  login: async (username: string, password: string):Promise<{access_token: string, token_type: string}> => {
    const response = await apiClient.post<{access_token: string, token_type: string}>('/auth/login', 
      new URLSearchParams({
        username,
        password,
      }),
      {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      }
    );
    return response.data;
  },

  forgotPassword: async (email: string): Promise<{message: string}> => {
    const response = await apiClient.post<{message: string}>('/auth/forgot-password', { email });
    return response.data;
  },

  resetPassword: async (token: string, new_password: string): Promise<{message: string}> => {
    const response = await apiClient.post<{message: string}>('/auth/reset-password', { token, new_password });
    return response.data;
  },

  forgotUsername: async (email: string): Promise<{message: string}> => {
    const response = await apiClient.post<{message: string}>('/auth/forgot-username', { email });
    return response.data;
  },

  getUsers: async (): Promise<any[]> => {
    const response = await apiClient.get<any[]>('/admin/users');
    return response.data;
  },
  
  register: async (fullName: string, username: string, email: string, password: string):Promise<User> => {
    const response = await apiClient.post<User>('/auth/register', {
      full_name: fullName,
      username,
      email,
      password,
    });
    return response.data;
  },
  
  getMe: async ():Promise<User> => {
    const response = await apiClient.get<User>('/me');
    return response.data;
  },
};
