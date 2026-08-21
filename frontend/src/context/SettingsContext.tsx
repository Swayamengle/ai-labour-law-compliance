import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { userSettingsApi, UserSettings } from '../api/userSettings';
import { useAuth } from './AuthContext';

interface SettingsContextType {
  settings: UserSettings | null;
  toggleDarkMode: () => Promise<void>;
  isLoading: boolean;
}

const SettingsContext = createContext<SettingsContextType | undefined>(undefined);

export const SettingsProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Apply dark mode class to html element
  useEffect(() => {
    if (settings?.dark_mode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [settings?.dark_mode]);

  useEffect(() => {
    if (user) {
      // Fetch settings on login
      userSettingsApi.getSettings()
        .then(data => {
          setSettings(data);
          setIsLoading(false);
        })
        .catch(err => {
          console.error("Failed to fetch settings", err);
          setIsLoading(false);
        });
    } else {
      // Clear settings on logout
      setSettings(null);
      setIsLoading(false);
    }
  }, [user]);

  const toggleDarkMode = async () => {
    if (!settings) return;
    
    // Optimistic update
    const previousState = settings.dark_mode;
    const newState = !previousState;
    setSettings({ ...settings, dark_mode: newState });

    try {
      await userSettingsApi.updateSettings({ dark_mode: newState });
    } catch (err) {
      console.error("Failed to update dark mode", err);
      // Rollback
      setSettings({ ...settings, dark_mode: previousState });
    }
  };

  return (
    <SettingsContext.Provider value={{ settings, toggleDarkMode, isLoading }}>
      {children}
    </SettingsContext.Provider>
  );
};

export const useSettings = () => {
  const context = useContext(SettingsContext);
  if (context === undefined) {
    throw new Error('useSettings must be used within a SettingsProvider');
  }
  return context;
};
