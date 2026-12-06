import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Scale, ArrowLeft } from 'lucide-react';
import PublicFooter from './PublicFooter';
import { ThemeToggle } from '../layout/ThemeToggle';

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
    <div className="min-h-screen bg-canvas flex flex-col font-sans text-primary selection:bg-accent/30 transition-colors duration-200">

      {/* Background elements */}
      <div className="bg-grid-dark fixed inset-0 opacity-0 dark:opacity-60 pointer-events-none [mask-image:radial-gradient(ellipse_75%_60%_at_50%_0%,black,transparent)]"></div>
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[800px] h-[500px] bg-accent/5 rounded-full blur-[120px] pointer-events-none"></div>

      {/* Header */}
      <header className="bg-surface/80 backdrop-blur-xl border-b border-border sticky top-0 z-50">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="bg-primary text-canvas p-1.5 rounded-lg shadow-sm transition-colors group-hover:bg-accent">
              <Scale className="w-5 h-5" />
            </div>
            <span className="font-bold text-xl tracking-tight text-primary group-hover:text-accent transition-colors">LexJuris</span>
          </Link>

          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <Link to="/" className="btn-secondary px-4 py-2 text-sm">
              <ArrowLeft className="w-4 h-4" />
              Back to Home
            </Link>
          </div>
        </div>
      </header>

      {/* Title band */}
      <main className="flex-1 w-full max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 pt-14 sm:pt-20 pb-16 sm:pb-24 relative z-10">
        <div className="mb-12 sm:mb-16 text-center md:text-left animate-fade-up">
          <div className="flex items-center justify-center md:justify-start gap-3 mb-5">
            <span className="h-px w-8 bg-accent/70"></span>
            <span className="eyebrow text-accent">LexJuris</span>
          </div>
          <h1 className="font-display text-4xl sm:text-5xl tracking-tight text-primary mb-5 text-balance">{title}</h1>
          <p className="text-lg text-secondary leading-relaxed max-w-2xl mx-auto md:mx-0">{description}</p>
        </div>

        <div className="space-y-10 sm:space-y-14">
          {children}
        </div>
      </main>

      {/* Footer */}
      <PublicFooter />
    </div>
  );
};

export default PublicPageLayout;
