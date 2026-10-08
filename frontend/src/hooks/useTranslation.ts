import { useSettings } from '../context/SettingsContext';

// Import translation files
import en from '../i18n/en.json';
import hi from '../i18n/hi.json';
import mr from '../i18n/mr.json';
import gu from '../i18n/gu.json';
import bn from '../i18n/bn.json';
import ta from '../i18n/ta.json';
import te from '../i18n/te.json';
import kn from '../i18n/kn.json';
import ml from '../i18n/ml.json';
import pa from '../i18n/pa.json';
import { useAuth } from '../context/AuthContext';

const translations: Record<string, any> = {
  en, hi, mr, gu, bn, ta, te, kn, ml, pa
};

export const useTranslation = () => {
  const { user } = useAuth();
  const { settings, guestLanguage } = useSettings();
  
  const currentLanguage = user ? (settings?.preferred_language || 'en') : (guestLanguage || 'en');
  
  const t = (key: string, fallback?: string): string => {
    // Check if the current language has the translation
    if (translations[currentLanguage] && translations[currentLanguage][key]) {
      return translations[currentLanguage][key];
    }
    
    // Fallback to English
    if (translations['en'] && translations['en'][key]) {
      return translations['en'][key];
    }
    
    // If key not found at all, return the fallback or the key itself
    return fallback || key;
  };

  const getVoiceLocale = (): string => {
    const localeMap: Record<string, string> = {
      'en': 'en-IN',
      'hi': 'hi-IN',
      'mr': 'mr-IN',
      'gu': 'gu-IN',
      'bn': 'bn-IN',
      'ta': 'ta-IN',
      'te': 'te-IN',
      'kn': 'kn-IN',
      'ml': 'ml-IN',
      'pa': 'pa-IN'
    };
    return localeMap[currentLanguage] || 'en-IN';
  };
  
  return { t, currentLanguage, getVoiceLocale };
};
