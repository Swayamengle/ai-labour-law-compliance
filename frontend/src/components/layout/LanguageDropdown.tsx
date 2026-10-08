import React, { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';

interface LanguageOption {
  value: string;
  native: string;
  english: string;
}

const LANGUAGES: LanguageOption[] = [
  { value: 'en', native: 'English', english: 'English' },
  { value: 'hi', native: 'हिन्दी', english: 'Hindi' },
  { value: 'mr', native: 'मराठी', english: 'Marathi' },
  { value: 'gu', native: 'ગુજરાતી', english: 'Gujarati' },
  { value: 'bn', native: 'বাংলা', english: 'Bengali' },
  { value: 'ta', native: 'தமிழ்', english: 'Tamil' },
  { value: 'te', native: 'తెలుగు', english: 'Telugu' },
  { value: 'kn', native: 'ಕನ್ನಡ', english: 'Kannada' },
  { value: 'ml', native: 'മലയാളം', english: 'Malayalam' },
  { value: 'pa', native: 'ਪੰਜਾਬੀ', english: 'Punjabi' },
];

interface LanguageDropdownProps {
  value: string;
  onChange: (value: string) => void;
  className?: string;
  menuClassName?: string;
  itemClassName?: string;
  activeItemClassName?: string;
  disabled?: boolean;
}

export const LanguageDropdown: React.FC<LanguageDropdownProps> = ({ 
  value, 
  onChange, 
  className = '', 
  menuClassName = 'bg-surface border border-border rounded-xl shadow-[var(--shadow-lift)] p-1.5',
  itemClassName = 'text-primary hover:bg-surface-inactive rounded-lg',
  activeItemClassName = 'bg-accent-light text-accent-ink font-semibold',
  disabled = false 
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dropdownStyle, setDropdownStyle] = useState<React.CSSProperties>({});

  const selectedOption = LANGUAGES.find(lang => lang.value === value) || LANGUAGES[0];

  useEffect(() => {
    if (!isOpen || !containerRef.current) return;

    const updatePosition = () => {
      const rect = containerRef.current!.getBoundingClientRect();
      const viewportHeight = window.innerHeight;
      const spaceBelow = viewportHeight - rect.bottom;
      const spaceAbove = rect.top;
      const dropdownHeight = 350; // conservative max height

      let top, bottom;
      if (spaceBelow < dropdownHeight && spaceAbove > spaceBelow) {
        // Open upwards
        bottom = viewportHeight - rect.top + 4;
      } else {
        // Open downwards
        top = rect.bottom + 4;
      }

      setDropdownStyle({
        position: 'fixed',
        top: top !== undefined ? `${top}px` : 'auto',
        bottom: bottom !== undefined ? `${bottom}px` : 'auto',
        right: window.innerWidth - rect.right, // align right edges
        maxHeight: '280px',
      });
    };

    updatePosition();
    window.addEventListener('scroll', updatePosition, true);
    window.addEventListener('resize', updatePosition);

    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        const portalEl = document.getElementById('language-dropdown-portal');
        if (portalEl && portalEl.contains(event.target as Node)) return;
        setIsOpen(false);
      }
    };
    
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsOpen(false);
    };

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEscape);
    
    return () => {
      window.removeEventListener('scroll', updatePosition, true);
      window.removeEventListener('resize', updatePosition);
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, [isOpen]);

  const handleSelect = (val: string) => {
    if (disabled) return;
    onChange(val);
    setIsOpen(false);
  };

  const dropdownContent = (
    <div id="language-dropdown-portal" style={dropdownStyle} className="z-[100] w-max">
      <ul
        className={`overflow-auto border focus:outline-none ${menuClassName}`}
        style={{ maxHeight: 'inherit' }}
        role="listbox"
        tabIndex={-1}
      >
        {LANGUAGES.map((lang) => {
          const isActive = value === lang.value;
          return (
            <li
              key={lang.value}
              className={`relative cursor-pointer select-none py-2 px-3 group/item transition-colors flex items-center justify-between gap-3 ${itemClassName} ${
                isActive ? activeItemClassName : 'font-medium'
              }`}
              role="option"
              aria-selected={isActive}
              onClick={() => handleSelect(lang.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  handleSelect(lang.value);
                }
              }}
              tabIndex={0}
              aria-label={`${lang.native} - ${lang.english}`}
            >
              <span className="block truncate" title={lang.value !== 'en' ? lang.english : undefined}>
                {lang.native}
              </span>
              {isActive && <Check className="w-4 h-4 text-accent shrink-0" />}
              
              {/* Tooltip for desktop hover - positions to the left since dropdown is right-aligned */}
              {lang.value !== 'en' && (
                <span className="absolute right-full top-1/2 -translate-y-1/2 mr-2 hidden group-hover/item:block bg-primary text-surface text-xs px-2 py-1 rounded-lg shadow-md whitespace-nowrap z-[110] pointer-events-none">
                  {lang.english}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );

  return (
    <div className="relative inline-block text-left" ref={containerRef}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => setIsOpen(!isOpen)}
        className={`${className} flex items-center justify-between gap-1.5 disabled:opacity-50`}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
      >
        <span className="truncate">{selectedOption.native}</span>
        <ChevronDown className={`w-4 h-4 text-neutral shrink-0 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && createPortal(dropdownContent, document.body)}
    </div>
  );
};
