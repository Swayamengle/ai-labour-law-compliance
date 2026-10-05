import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Scale, ArrowLeft } from 'lucide-react';
import PublicFooter from './PublicFooter';

interface PublicPageLayoutProps {
  children: React.ReactNode;
  title: string;
  description: string;
}

const PublicPageLayout: React.FC<PublicPageLayoutProps> = ({ children, title, description }) => {
  useEffect(() => {
    window.scrollTo(0, 0);
  }, []);

  return (
    <div className="dark min-h-screen bg-[#0F172A] flex flex-col font-sans text-white selection:bg-accent/30">
      
      {/* Background elements */}
      <div className="fixed inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAiIGhlaWdodD0iMjAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGNpcmNsZSBjeD0iMiIgY3k9IjIiIHI9IjIiIGZpbGw9IiNmZmYiLz48L3N2Zz4=')] opacity-[0.02] pointer-events-none"></div>
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[800px] h-[500px] bg-accent/5 rounded-full blur-[120px] pointer-events-none"></div>

      {/* Header */}
      <header className="bg-[#0F172A]/90 backdrop-blur-md border-b border-[#1E293B] sticky top-0 z-50">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="bg-[#F8FAFC] text-[#0F172A] p-1.5 rounded-sm shadow-sm transition-colors group-hover:bg-accent">
              <Scale className="w-5 h-5" />
            </div>
            <span className="font-bold text-xl tracking-tight text-white group-hover:text-accent transition-colors">LexJuris</span>
          </Link>
          
          <Link to="/" className="flex items-center gap-2 text-sm font-bold text-[#94A3B8] hover:text-white transition-colors bg-[#1E293B] px-4 py-2 rounded-sm border border-[#334155] shadow-sm">
            <ArrowLeft className="w-4 h-4" />
            Back to Home
          </Link>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 w-full max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16 relative z-10">
        <div className="mb-12 text-center md:text-left">
          <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white mb-4">{title}</h1>
          <p className="text-lg text-[#94A3B8] font-medium leading-relaxed">{description}</p>
        </div>
        
        <div className="space-y-8">
          {children}
        </div>
      </main>

      {/* Footer */}
      <PublicFooter />
    </div>
  );
};

export default PublicPageLayout;
