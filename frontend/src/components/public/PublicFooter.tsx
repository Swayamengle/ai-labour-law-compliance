import React from 'react';
import { Link } from 'react-router-dom';
import { Scale } from 'lucide-react';
import { useTranslation } from '../../hooks/useTranslation';

const PublicFooter: React.FC = () => {
  const { t } = useTranslation();

  return (
    <footer className="bg-surface py-14 sm:py-16 border-t border-border z-10 relative mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Brand mark row + link columns */}
        <div className="grid gap-10 md:grid-cols-[1.5fr_1fr_1fr] mb-12 pb-12 border-b border-border">
          <div>
            <Link to="/" className="inline-flex items-center gap-3 group">
              <div className="bg-primary text-canvas p-2 rounded-xl transition-colors group-hover:bg-accent group-hover:text-primary">
                <Scale className="w-5 h-5" />
              </div>
              <span className="font-bold text-xl tracking-tight text-primary">LexJuris</span>
            </Link>
            <p className="mt-5 text-xs text-neutral leading-relaxed max-w-md font-medium">
              <strong className="text-secondary font-bold">Regulatory Disclaimer:</strong> LexJuris provides AI-powered compliance insights and document analysis based on Indian employment and workplace laws. This platform is an assistive tool for legal and HR professionals and is <strong className="text-secondary">not a substitute for formal advocate representation or binding legal counsel.</strong>
            </p>
          </div>

          <nav aria-label="Product">
            <h3 className="eyebrow text-neutral mb-5">Product</h3>
            <ul className="space-y-3.5 text-sm font-medium">
              <li><Link to="/platform" className="text-secondary hover:text-accent transition-colors">{t("footer.platform")}</Link></li>
              <li><Link to="/compliance" className="text-secondary hover:text-accent transition-colors">{t("footer.compliance")}</Link></li>
              <li><Link to="/security" className="text-secondary hover:text-accent transition-colors">{t("footer.security")}</Link></li>
              <li><Link to="/support" className="text-secondary hover:text-accent transition-colors">{t("footer.support")}</Link></li>
            </ul>
          </nav>

          <nav aria-label="Legal">
            <h3 className="eyebrow text-neutral mb-5">Legal</h3>
            <ul className="space-y-3.5 text-sm font-medium">
              <li><Link to="/privacy-policy" className="text-secondary hover:text-accent transition-colors">{t("footer.privacyPolicy")}</Link></li>
              <li><Link to="/terms-of-service" className="text-secondary hover:text-accent transition-colors">{t("footer.termsOfService")}</Link></li>
            </ul>
          </nav>
        </div>

        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
          <p className="text-xs text-neutral font-medium">&copy; {new Date().getFullYear()} LexJuris Compliance Platform. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
};

export default PublicFooter;
