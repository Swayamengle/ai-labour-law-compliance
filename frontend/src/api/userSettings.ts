import { apiClient } from './client';

export interface UserSettings {
  dark_mode: boolean;
}

export const userSettingsApi = {
  getSettings: async (): Promise<UserSettings> => {
    const response = await apiClient.get<UserSettings>('/users/me/settings');
    return response.data;
  },
  
  updateSettings: async (settings: { dark_mode: boolean }): Promise<UserSettings> => {
    const response = await apiClient.patch<UserSettings>('/users/me/settings', settings);
    return response.data;
  }
};
