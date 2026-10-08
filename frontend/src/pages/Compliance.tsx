import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { AlertCircle, FileCheck, BrainCircuit, Library } from 'lucide-react';

const Compliance: React.FC = () => {
  return (
    <PublicPageLayout 
      title="Compliance Analysis" 
      description="Understand how LexJuris identifies risks and generates explainable compliance reports."
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md overflow-hidden">
        <div className="p-6 sm:p-8 border-b border-[#334155]">
          <h2 className="text-xl font-bold text-white mb-4">Indian Employment Law Context</h2>
          <p className="text-[#94A3B8] leading-relaxed">
            LexJuris evaluates employment contracts strictly against Indian employment and workplace laws. The platform leverages a specialized knowledge base of statutes, including but not limited to the Industrial Disputes Act, the Shops and Establishments Act, and various State-specific regulations to ensure relevant compliance checking.
          </p>
        </div>

        <div className="p-6 sm:p-8 bg-[#0F172A]/50">
          <h3 className="text-lg font-bold text-white mb-6">Core Compliance Features</h3>
          
          <div className="space-y-6">
            <div className="flex gap-4">
              <div className="w-10 h-10 rounded-full bg-[#1E293B] border border-[#334155] flex items-center justify-center shrink-0">
                <BrainCircuit className="w-5 h-5 text-accent" />
              </div>
              <div>
                <h4 className="font-bold text-white mb-1">Risk Identification Engine</h4>
                <p className="text-sm text-[#94A3B8] leading-relaxed">
                  The AI identifies problematic clauses, such as overly broad non-competes, unreasonable notice periods, unfair termination policies, and missing statutory obligations, flagging them for manual review.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-10 h-10 rounded-full bg-[#1E293B] border border-[#334155] flex items-center justify-center shrink-0">
                <Library className="w-5 h-5 text-accent" />
              </div>
              <div>
                <h4 className="font-bold text-white mb-1">Grounded Context Retrieval</h4>
                <p className="text-sm text-[#94A3B8] leading-relaxed">
                  Rather than relying on generalized LLM knowledge, LexJuris retrieves specific chunks of legal text related to the contract clause before generating an analysis, drastically reducing hallucinations.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-10 h-10 rounded-full bg-[#1E293B] border border-[#334155] flex items-center justify-center shrink-0">
                <AlertCircle className="w-5 h-5 text-accent" />
              </div>
              <div>
                <h4 className="font-bold text-white mb-1">Explainable Findings</h4>
                <p className="text-sm text-[#94A3B8] leading-relaxed">
                  Every identified risk is accompanied by an explanation. The platform tells you not only *what* is potentially non-compliant, but *why*, citing the relevant legal context.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-10 h-10 rounded-full bg-[#1E293B] border border-[#334155] flex items-center justify-center shrink-0">
                <FileCheck className="w-5 h-5 text-accent" />
              </div>
              <div>
                <h4 className="font-bold text-white mb-1">Structured Reporting</h4>
                <p className="text-sm text-[#94A3B8] leading-relaxed">
                  Compliance analyses can be viewed in a conversational interface or compiled into a structured compliance report detailing the overall risk posture of the document.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </PublicPageLayout>
  );
};

export default Compliance;
