import React, { useState } from 'react';
import { X, Moon, Sun, Settings, Loader2, LogOut, Globe, ChevronRight } from 'lucide-react';
import { useSettings } from '../../context/SettingsContext';
import { useAuth } from '../../context/AuthContext';
import { useTranslation } from '../../hooks/useTranslation';
import { LanguageDropdown } from '../layout/LanguageDropdown';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  const { settings, toggleDarkMode, changeLanguage, isLoading, guestLanguage } = useSettings();
  const { user, logout } = useAuth();
  const { t } = useTranslation();
  const [isToggling, setIsToggling] = useState(false);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

  if (!isOpen) return null;

  const handleToggle = async () => {
    setIsToggling(true);
    await toggleDarkMode();
    setIsToggling(false);
  };

  const handleClose = () => {
    setShowLogoutConfirm(false);
    onClose();
  };

  if (showLogoutConfirm) {
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-md p-4">
        <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-sm overflow-hidden border border-border p-6 animate-fade-up">
          <h3 className="text-lg font-bold text-primary mb-2 tracking-tight">{t("settings.logout")}?</h3>
          <p className="text-sm text-secondary mb-6 leading-relaxed">
            {t("settings.logoutConfirm")}
          </p>
          <div className="flex justify-end gap-3">
            <button
              onClick={() => setShowLogoutConfirm(false)}
              className="btn-secondary px-4 py-2 text-sm"
            >
              {t("settings.cancel")}
            </button>
            <button
              onClick={() => {
                setShowLogoutConfirm(false);
                logout();
              }}
              className="px-4 py-2 text-sm font-bold text-white bg-red-600 hover:bg-red-700 rounded-xl transition-colors flex items-center gap-2"
            >
              {t("settings.logout")}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-md p-4">
      <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md overflow-hidden transform transition-all border border-border animate-fade-up">
        
        {/* Header */}
        <div className="px-6 py-4 border-b border-border flex justify-between items-center bg-canvas">
          <div className="flex items-center gap-2.5">
            <div className="p-1.5 rounded-lg bg-accent-light">
              <Settings className="w-5 h-5 text-accent" />
            </div>
            <h2 className="text-lg font-bold text-primary tracking-tight">{t("settings.title")}</h2>
          </div>
          <button 
            onClick={handleClose}
            className="text-neutral hover:text-primary transition-colors p-1.5 rounded-lg hover:bg-surface-inactive"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto max-h-[80vh]">
          {/* Account Section */}
          <div className="mb-7">
            <h3 className="eyebrow text-neutral mb-3">{t("settings.account")}</h3>
            <div className="flex items-center justify-between p-4 bg-canvas rounded-xl border border-border">
              <div className="min-w-0">
                <p className="text-sm font-bold text-primary truncate">{user?.username || "Username not set"}</p>
                <p className="text-xs font-medium text-secondary mt-1 truncate">{user?.email}</p>
              </div>
              <div className="bg-surface-inactive px-2.5 py-1 rounded-full text-[11px] font-bold text-secondary uppercase tracking-wide border border-border shrink-0 ml-3">
                {user?.role}
              </div>
            </div>
          </div>

          {/* Theme Section */}
          <div className="mb-7">
            <h3 className="eyebrow text-neutral mb-3">{t("settings.appearance")}</h3>
            <div className="flex items-center justify-between p-4 bg-canvas rounded-xl border border-border">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-accent-light text-accent">
                  {settings?.dark_mode ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
                </div>
                <div>
                  <p className="font-bold text-primary text-sm">{settings?.dark_mode ? t("settings.darkMode") : t("settings.lightMode")}</p>
                  <p className="text-xs font-medium text-secondary">
                    {t("settings.switchTheme")}
                  </p>
                </div>
              </div>

              {isLoading ? (
                <Loader2 className="w-5 h-5 animate-spin text-neutral" />
              ) : (
                <button
                  onClick={handleToggle}
                  disabled={isToggling}
                  aria-label={t("settings.switchTheme")}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none shrink-0 ${
                    settings?.dark_mode ? 'bg-accent' : 'bg-border-strong'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                      settings?.dark_mode ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              )}
            </div>
          </div>

          {/* Language Section */}
          <div className="mb-7">
            <h3 className="eyebrow text-neutral mb-3">{t("settings.preferences")}</h3>
            <div className="flex items-center justify-between gap-3 p-4 bg-canvas rounded-xl border border-border">
              <div className="flex items-center gap-3 min-w-0">
                <div className="p-2 rounded-xl bg-accent-light text-accent shrink-0">
                  <Globe className="w-5 h-5" />
                </div>
                <div className="min-w-0">
                  <p className="font-bold text-primary text-sm">{t("settings.language")}</p>
                  <p className="text-xs font-medium text-secondary">
                    {t("settings.chooseLanguage")}
                  </p>
                </div>
              </div>

              <LanguageDropdown
                value={user ? settings?.preferred_language || 'en' : guestLanguage}
                onChange={changeLanguage}
                disabled={isLoading}
                className="bg-surface border border-border-strong rounded-xl text-sm font-medium text-primary px-3 py-2 w-[150px] shrink-0 hover:border-accent transition-colors"
              />
            </div>
          </div>


          {/* Support Section */}
          <div className="mb-7">
            <h3 className="eyebrow text-neutral mb-3">{t("settings.support")}</h3>
            <div className="p-4 bg-canvas rounded-xl border border-border flex justify-between items-center gap-3 cursor-pointer hover:border-accent/50 hover:shadow-soft transition-all" onClick={() => {
              onClose();
              window.location.href = '/app/support';
            }}>
              <div className="min-w-0">
                <p className="font-bold text-primary text-sm">{t("settings.contactSupport")}</p>
                <p className="text-xs font-medium text-secondary mt-0.5">{t("settings.contactSupportDesc")}</p>
              </div>
              <ChevronRight className="w-5 h-5 text-neutral shrink-0" />
            </div>
          </div>

          {/* Session Section */}
          <div>
            <button
              onClick={() => setShowLogoutConfirm(true)}
              className="w-full flex items-center justify-center gap-2 p-3 text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/40 hover:bg-red-100 dark:hover:bg-red-950/60 rounded-xl border border-red-200 dark:border-red-800 transition-colors font-bold text-sm"
            >
              <LogOut className="w-4 h-4" />
              {t("settings.logout")}
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-border bg-canvas flex justify-end">
          <button
            onClick={handleClose}
            className="btn-primary px-6 py-2 text-sm"
          >
            {t("settings.done")}
          </button>
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;
