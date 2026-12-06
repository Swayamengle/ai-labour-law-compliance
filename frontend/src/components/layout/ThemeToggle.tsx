import React from 'react';
import { Sun, Moon } from 'lucide-react';
import { useSettings } from '../../context/SettingsContext';

interface ThemeToggleProps {
  className?: string;
}

export const ThemeToggle: React.FC<ThemeToggleProps> = ({ className = '' }) => {
  const { isDarkMode, toggleDarkMode } = useSettings();

  return (
    <button
      type="button"
      onClick={toggleDarkMode}
      aria-label={isDarkMode ? 'Switch to light mode' : 'Switch to dark mode'}
      title={isDarkMode ? 'Switch to light mode' : 'Switch to dark mode'}
      className={`inline-flex items-center justify-center rounded-xl border border-border bg-surface/80 p-2 text-secondary backdrop-blur transition-colors hover:border-border-strong hover:text-primary ${className}`}
    >
      {isDarkMode ? (
        <Sun className="h-4 w-4 text-amber-400" />
      ) : (
        <Moon className="h-4 w-4 text-slate-700" />
      )}
    </button>
  );
};
