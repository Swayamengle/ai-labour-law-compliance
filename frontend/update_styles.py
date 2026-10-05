import os

replacements = {
    'bg-slate-50': 'bg-canvas',
    'text-slate-800': 'text-primary',
    'text-slate-900': 'text-primary',
    'text-slate-700': 'text-primary',
    'text-slate-600': 'text-secondary',
    'text-slate-500': 'text-secondary',
    'text-slate-400': 'text-neutral',
    'text-slate-300': 'text-neutral',
    'bg-white': 'bg-surface',
    'border-slate-200': 'border-border',
    'border-slate-300': 'border-border-strong',
    'border-slate-100': 'border-border',
    'border-slate-800': 'border-border',
    'border-slate-700': 'border-border',
    'bg-slate-900': 'bg-primary',
    'bg-slate-800': 'bg-surface-inactive',
    'bg-slate-700': 'bg-border',
    'bg-slate-100': 'bg-surface-inactive',
    'text-slate-200': 'text-surface',
    'text-accent': 'text-primary',
    'bg-accent': 'bg-primary',
    'hover:bg-accent-hover': 'hover:bg-[#0A0D11]',
    'hover:text-accent-hover': 'hover:text-secondary',
    'ring-accent': 'ring-primary',
    'border-accent': 'border-primary',
    'rounded-md': 'rounded-sm',
    'rounded-lg': 'rounded-md',
    'rounded-2xl': 'rounded-lg',
    'shadow': 'shadow-[0px_4px_12px_rgba(18,23,31,0.06)]',
    'shadow-sm': 'shadow-[0px_4px_12px_rgba(18,23,31,0.06)]',
    'bg-blue-50': 'bg-surface-inactive',
    'bg-blue-100': 'bg-surface-inactive',
    'text-blue-700': 'text-primary',
    'text-blue-600': 'text-primary',
    'bg-green-50': 'bg-[#F0FDF4]',
    'border-green-200': 'border-[#bbf7d0]',
    'border-green-500': 'border-[#15803D]',
    'text-green-700': 'text-[#166534]',
    'bg-green-100': 'bg-[#F0FDF4]',
    'text-green-600': 'text-[#166534]',
    'bg-red-50': 'bg-[#FEF2F2]',
    'border-red-200': 'border-[#FCA5A5]',
    'border-red-500': 'border-[#B91C1C]',
    'text-red-700': 'text-[#991B1B]',
    'text-red-600': 'text-[#B91C1C]',
    'text-blue-500': 'text-primary',
    'bg-yellow-50': 'bg-[#FFFBEB]',
    'border-yellow-200': 'border-[#FDE68A]',
    'border-yellow-500': 'border-[#B45309]',
    'text-yellow-700': 'text-[#92400E]',
    'text-yellow-800': 'text-[#92400E]',
    'font-extrabold': 'font-bold tracking-tight',
}

files_to_update = [
    'c:/Users/swaya/OneDrive/Desktop/Legal-ai-project/frontend/src/components/settings/SettingsModal.tsx',
    'c:/Users/swaya/OneDrive/Desktop/Legal-ai-project/frontend/src/components/documents/DocumentPanel.tsx',
    'c:/Users/swaya/OneDrive/Desktop/Legal-ai-project/frontend/src/components/compliance/ComplianceDashboard.tsx',
    'c:/Users/swaya/OneDrive/Desktop/Legal-ai-project/frontend/src/components/compliance/TopicCard.tsx',
    'c:/Users/swaya/OneDrive/Desktop/Legal-ai-project/frontend/src/pages/AdminDashboard.tsx',
]

for file_path in files_to_update:
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        for old, new in replacements.items():
            content = content.replace(old, new)
            
        # specifically fix any dark mode classes that might have been messed up
        content = content.replace('dark:bg-primary', 'dark:bg-[#0A0D11]')
            
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'Updated {file_path}')
