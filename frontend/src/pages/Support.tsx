import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { HelpCircle, FileQuestion, Settings, MessageSquare } from 'lucide-react';
import { Link } from 'react-router-dom';

const Support: React.FC = () => {
  return (
    <PublicPageLayout 
      title="Help & Support" 
      description="Find answers to common questions and learn how to use the LexJuris platform."
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md p-6 sm:p-8 mb-8">
        <h2 className="text-xl font-bold text-white mb-6">Frequently Asked Questions</h2>
        
        <div className="space-y-4">
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <h3 className="font-bold text-white mb-2 flex items-center gap-2">
              <FileQuestion className="w-4 h-4 text-accent" />
              What types of documents can I upload?
            </h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              LexJuris currently supports standard PDF documents. It works best with employment contracts, offer letters, appointment letters, and non-disclosure agreements. Ensure your PDFs have clear text for the best OCR and extraction results.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <h3 className="font-bold text-white mb-2 flex items-center gap-2">
              <Settings className="w-4 h-4 text-accent" />
              How do I reset my password or username?
            </h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              If you have forgotten your password or username, use the "Forgot Password" or "Forgot Username" links on the Login page. A secure recovery link will be sent to the email address associated with your account.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <h3 className="font-bold text-white mb-2 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-accent" />
              How does the chat interface work?
            </h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Once you upload a document, you can chat with the AI about it. The AI uses the uploaded document as context to answer questions, highlight specific clauses, and generate compliance reports based on Indian employment and workplace laws.
            </p>
          </div>
        </div>
      </div>

      <div className="bg-[#0B1120] border border-[#334155] p-6 rounded-md flex items-start gap-4">
        <div className="w-10 h-10 rounded-full bg-[#1E293B] flex items-center justify-center shrink-0">
          <HelpCircle className="w-5 h-5 text-accent" />
        </div>
        <div>
          <h3 className="text-lg font-bold text-white mb-2">Need further assistance?</h3>
          <p className="text-[#94A3B8] text-sm leading-relaxed mb-4">
            If you are experiencing technical difficulties, bugs, or have questions that aren't answered here, you can manage your account through the platform dashboard. Note: As this is an academic/research project, direct email support is currently not monitored 24/7.
          </p>
          <Link to="/login" className="inline-block bg-[#1E293B] hover:bg-[#334155] text-white font-bold py-2 px-4 rounded-sm border border-[#475569] transition-colors text-sm">
            Go to Login
          </Link>
        </div>
      </div>
    </PublicPageLayout>
  );
};

export default Support;
