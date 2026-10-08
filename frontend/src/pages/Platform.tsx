import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { UploadCloud, Search, Scale, FileText, BrainCircuit, ShieldAlert } from 'lucide-react';

const Platform: React.FC = () => {
  return (
    <PublicPageLayout 
      title="The LexJuris Platform" 
      description="An intelligent AI framework for analyzing employment contracts and predicting employment law compliance risks."
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md p-6 sm:p-8">
        <h2 className="text-xl font-bold text-white mb-6">How The Platform Works</h2>
        
        <div className="grid sm:grid-cols-2 gap-6">
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <UploadCloud className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">1. Document Upload</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Upload your employment contracts, offer letters, or NDAs in standard PDF format securely to your private workspace.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <Search className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">2. Text Extraction</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Our system uses specialized document parsers and Optical Character Recognition (OCR) to extract unstructured text from your uploaded documents.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <Scale className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">3. Legal Context Retrieval</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Using a robust Retrieval-Augmented Generation (RAG) pipeline backed by ChromaDB, the system retrieves relevant Indian employment and workplace law clauses, statutes, and guidelines.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <BrainCircuit className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">4. AI-Based Analysis</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              The AI engine compares the extracted contract text against the retrieved legal context to accurately evaluate the legality and fairness of the clauses.
            </p>
          </div>
          
          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <ShieldAlert className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">5. Compliance Identification</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              The platform tags problematic clauses with severity levels (e.g., Non-Compliant, Requires Review) identifying potential risks such as excessive notice periods or unfair non-competes.
            </p>
          </div>

          <div className="bg-[#0F172A] border border-[#334155] p-5 rounded-sm">
            <FileText className="w-6 h-6 text-accent mb-3" />
            <h3 className="font-bold text-white mb-2">6. Explainable Reporting</h3>
            <p className="text-sm text-[#94A3B8] leading-relaxed">
              Generate clear, structured compliance reports providing direct citations, explanations for why a clause is problematic, and actionable recommendations.
            </p>
          </div>
        </div>
      </div>
      
      <div className="bg-[#0B1120] border-l-4 border-accent p-6 rounded-r-md">
        <h3 className="text-lg font-bold text-white mb-2">Built for Indian Employment Law</h3>
        <p className="text-[#94A3B8] text-sm leading-relaxed">
          The LexJuris AI platform's underlying RAG architecture is strictly constrained to utilize Indian employment and workplace legislations, ensuring highly localized, accurate context generation rather than generalized international advice.
        </p>
      </div>
    </PublicPageLayout>
  );
};

export default Platform;
