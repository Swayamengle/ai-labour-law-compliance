import React, { useState } from 'react';
import { X, Moon, Sun, Settings, Loader2, LogOut, Globe } from 'lucide-react';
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
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#12171F]/40 backdrop-blur-sm">
        <div className="bg-surface rounded-md shadow-lg w-full max-w-sm overflow-hidden border border-border p-6">
          <h3 className="text-lg font-bold text-primary mb-2">{t("settings.logout")}?</h3>
          <p className="text-sm text-secondary mb-6">
            {t("settings.logoutConfirm")}
          </p>
          <div className="flex justify-end gap-3">
            <button
              onClick={() => setShowLogoutConfirm(false)}
              className="px-4 py-2 text-sm font-bold text-primary bg-canvas hover:bg-border rounded-sm transition-colors"
            >
              {t("settings.cancel")}
            </button>
            <button
              onClick={() => {
                setShowLogoutConfirm(false);
                logout();
              }}
              className="px-4 py-2 text-sm font-bold text-white bg-[#B91C1C] hover:bg-[#991B1B] rounded-sm transition-colors flex items-center gap-2"
            >
              {t("settings.logout")}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#12171F]/40 backdrop-blur-sm">
      <div className="bg-surface rounded-md shadow-lg w-full max-w-md overflow-hidden transform transition-all border border-border">
        
        {/* Header */}
        <div className="px-6 py-4 border-b border-border flex justify-between items-center bg-canvas">
          <div className="flex items-center gap-2">
            <Settings className="w-5 h-5 text-primary" />
            <h2 className="text-lg font-bold text-primary">{t("settings.title")}</h2>
          </div>
          <button 
            onClick={handleClose}
            className="text-neutral hover:text-primary transition-colors p-1"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto max-h-[80vh]">
          {/* Account Section */}
          <div className="mb-8">
            <h3 className="text-xs font-bold text-neutral uppercase tracking-widest mb-4">{t("settings.account")}</h3>
            <div className="flex items-center justify-between p-4 bg-canvas rounded-sm border border-border-strong">
              <div>
                <p className="text-sm font-bold text-primary">{user?.username || "Username not set"}</p>
                <p className="text-xs font-medium text-secondary mt-1">{user?.email}</p>
              </div>
              <div className="bg-surface-inactive px-2 py-1 rounded-sm text-xs font-bold text-secondary uppercase border border-border">
                {user?.role}
              </div>
            </div>
          </div>

          {/* Theme Section */}
          <div className="mb-8">
            <h3 className="text-xs font-bold text-neutral uppercase tracking-widest mb-4">{t("settings.appearance")}</h3>
            <div className="flex items-center justify-between p-4 bg-canvas rounded-sm border border-border-strong">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-sm ${settings?.dark_mode ? 'bg-[#1E1B4B] text-[#818CF8]' : 'bg-[#FFFBEB] text-[#B45309]'}`}>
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
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none ${
                    settings?.dark_mode ? 'bg-accent' : 'bg-border-strong'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-surface transition-transform ${
                      settings?.dark_mode ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              )}
            </div>
          </div>

          {/* Language Section */}
          <div className="mb-8">
            <h3 className="text-xs font-bold text-neutral uppercase tracking-widest mb-4">{t("settings.preferences")}</h3>
            <div className="flex items-center justify-between p-4 bg-canvas rounded-sm border border-border-strong">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-sm bg-surface-inactive text-primary">
                  <Globe className="w-5 h-5" />
                </div>
                <div>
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
                className="bg-surface border border-border rounded-sm text-sm font-medium text-primary px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-accent w-[140px]"
              />
            </div>
          </div>


          {/* Support Section */}
          <div className="mb-8">
            <h3 className="text-xs font-bold text-neutral uppercase tracking-widest mb-4">{t("settings.support")}</h3>
            <div className="p-4 bg-canvas rounded-sm border border-border-strong flex justify-between items-center cursor-pointer hover:border-accent transition-colors" onClick={() => {
              onClose();
              window.location.href = '/app/support';
            }}>
              <div>
                <p className="font-bold text-primary text-sm">{t("settings.contactSupport")}</p>
                <p className="text-xs font-medium text-secondary">{t("settings.contactSupportDesc")}</p>
              </div>
            </div>
          </div>

          {/* Session Section */}
          <div>
            <button
              onClick={() => setShowLogoutConfirm(true)}
              className="w-full flex items-center justify-center gap-2 p-3 text-[#B91C1C] dark:text-[#EF4444] bg-[#FEF2F2] dark:bg-[#7F1D1D]/20 hover:bg-[#FEE2E2] rounded-sm border border-[#FCA5A5] dark:border-[#7F1D1D] transition-colors font-bold text-sm"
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
            className="px-6 py-2 bg-primary hover:bg-[#0A0D11] text-surface rounded-sm transition-colors font-bold text-sm shadow-sm"
          >
            {t("settings.done")}
          </button>
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;
