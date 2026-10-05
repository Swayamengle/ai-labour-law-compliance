import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { Lock, UserCheck, Shield, Database } from 'lucide-react';

const Security: React.FC = () => {
  return (
    <PublicPageLayout 
      title="Security & Data Handling" 
      description="Learn about how LexJuris protects your account and handles your uploaded documents."
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md p-6 sm:p-8 mb-8">
        <h2 className="text-xl font-bold text-white mb-6">Security Infrastructure</h2>
        
        <div className="grid sm:grid-cols-2 gap-6">
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <Lock className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">Secure Authentication</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              LexJuris uses standard, secure authentication protocols. Passwords are cryptographically hashed and never stored in plain text.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <UserCheck className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">Access Control</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Strict role-based access control (RBAC) and protected routing ensure that standard users cannot access administrative dashboards or other users' data.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <Database className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">Isolated Workspaces</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Each user's chats and documents are strictly isolated. The backend architecture enforces data separation at the database level.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <Shield className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">Document Handling</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Uploaded PDFs are stored locally on the server backend to perform OCR and text extraction. File system access is highly restricted.
            </p>
          </div>
        </div>
      </div>

      <div className="bg-[#0B1120] border border-[#334155] p-6 rounded-md">
        <h3 className="text-lg font-bold text-white mb-3">Responsible AI Usage</h3>
        <p className="text-[#94A3B8] text-sm leading-relaxed mb-4">
          LexJuris integrates with advanced large language models (such as Google Gemini) to perform complex analysis. When analyzing your contracts, text chunks extracted from your documents are securely transmitted to these external AI providers for processing.
        </p>
        <p className="text-[#94A3B8] text-sm leading-relaxed">
          We recommend exercising caution when uploading documents containing highly sensitive personal identifiable information (PII) or confidential corporate secrets until you have reviewed our full Privacy Policy.
        </p>
      </div>
    </PublicPageLayout>
  );
};

export default Security;
