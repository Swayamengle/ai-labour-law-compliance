import React from 'react';
import { Link } from 'react-router-dom';
import { Scale } from 'lucide-react';
import { useTranslation } from '../../hooks/useTranslation';

const PublicFooter: React.FC = () => {
  const { t } = useTranslation();

  return (
    <footer className="bg-[#050811] py-16 border-t border-[#1E293B] z-10 relative mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-8 mb-12 pb-12 border-b border-[#1E293B]">
          <Link to="/" className="flex items-center gap-3 hover:opacity-90 transition-opacity">
            <div className="bg-[#1E293B] text-white p-2 rounded-sm">
              <Scale className="w-5 h-5" />
            </div>
            <span className="font-bold text-xl tracking-tight text-white">LexJuris</span>
          </Link>
          
          <div className="flex flex-wrap gap-8 text-sm font-bold text-[#64748B]">
            <Link to="/platform" className="hover:text-accent transition-colors">{t("footer.platform")}</Link>
            <Link to="/compliance" className="hover:text-accent transition-colors">{t("footer.compliance")}</Link>
            <Link to="/security" className="hover:text-accent transition-colors">{t("footer.security")}</Link>
            <Link to="/support" className="hover:text-accent transition-colors">{t("footer.support")}</Link>
          </div>
        </div>
        
        <div className="text-xs text-[#64748B] space-y-6 font-medium max-w-4xl">
          <p className="leading-relaxed">
            <strong className="text-[#94A3B8] font-bold">Regulatory Disclaimer:</strong> LexJuris provides AI-powered compliance insights and document analysis based on Indian employment and workplace laws. This platform is an assistive tool for legal and HR professionals and is <strong className="text-[#94A3B8]">not a substitute for formal advocate representation or binding legal counsel.</strong>
          </p>
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 pt-4">
            <p>&copy; {new Date().getFullYear()} LexJuris Compliance Platform. All rights reserved.</p>
            <div className="flex gap-6">
              <Link to="/privacy-policy" className="hover:text-white transition-colors font-bold">{t("footer.privacyPolicy")}</Link>
              <Link to="/terms-of-service" className="hover:text-white transition-colors font-bold">{t("footer.termsOfService")}</Link>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default PublicFooter;
