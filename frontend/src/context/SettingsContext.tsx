import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { userSettingsApi, UserSettings } from '../api/userSettings';
import { useAuth } from './AuthContext';

interface SettingsContextType {
  settings: UserSettings | null;
  toggleDarkMode: () => Promise<void>;
  changeLanguage: (lang: string) => Promise<void>;
  isLoading: boolean;
  guestLanguage: string;
  setGuestLanguage: (lang: string) => void;
}

const SettingsContext = createContext<SettingsContextType | undefined>(undefined);

export const SettingsProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [guestLanguage, setGuestLanguageState] = useState<string>(() => {
    return localStorage.getItem('guest_preferred_language') || 'en';
  });

  const setGuestLanguage = (lang: string) => {
    setGuestLanguageState(lang);
    localStorage.setItem('guest_preferred_language', lang);
  };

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
          // If they had a guest language and it differs, we could sync it up.
          // For simplicity, we just use their db settings.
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

  const changeLanguage = async (lang: string) => {
    if (!user) {
      setGuestLanguage(lang);
      return;
    }
    
    if (!settings) return;

    // Optimistic update
    const previousState = settings.preferred_language;
    setSettings({ ...settings, preferred_language: lang });

    try {
      await userSettingsApi.updateSettings({ preferred_language: lang });
    } catch (err) {
      console.error("Failed to update language", err);
      // Rollback
      setSettings({ ...settings, preferred_language: previousState });
    }
  };

  return (
    <SettingsContext.Provider value={{ settings, toggleDarkMode, changeLanguage, isLoading, guestLanguage, setGuestLanguage }}>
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
