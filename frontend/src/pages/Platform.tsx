import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { UploadCloud, Search, Scale, FileText, BrainCircuit, ShieldAlert, Landmark } from 'lucide-react';

const steps = [
  {
    icon: UploadCloud,
    title: '1. Document Upload',
    body: 'Upload your employment contracts, offer letters, or NDAs in standard PDF format securely to your private workspace.',
  },
  {
    icon: Search,
    title: '2. Text Extraction',
    body: 'Our system uses specialized document parsers and Optical Character Recognition (OCR) to extract unstructured text from your uploaded documents.',
  },
  {
    icon: Scale,
    title: '3. Legal Context Retrieval',
    body: 'Using a robust Retrieval-Augmented Generation (RAG) pipeline backed by ChromaDB, the system retrieves relevant Indian employment and workplace law clauses, statutes, and guidelines.',
  },
  {
    icon: BrainCircuit,
    title: '4. AI-Based Analysis',
    body: 'The AI engine compares the extracted contract text against the retrieved legal context to accurately evaluate the legality and fairness of the clauses.',
  },
  {
    icon: ShieldAlert,
    title: '5. Compliance Identification',
    body: 'The platform tags problematic clauses with severity levels (e.g., Non-Compliant, Requires Review) identifying potential risks such as excessive notice periods or unfair non-competes.',
  },
  {
    icon: FileText,
    title: '6. Explainable Reporting',
    body: 'Generate clear, structured compliance reports providing direct citations, explanations for why a clause is problematic, and actionable recommendations.',
  },
];

const Platform: React.FC = () => {
  return (
    <PublicPageLayout
      title="The LexJuris Platform"
      description="An intelligent AI framework for analyzing employment contracts and predicting employment law compliance risks."
    >
      <section className="animate-fade-up" style={{ animationDelay: '80ms' }}>
        <p className="eyebrow text-accent mb-3">End-to-end pipeline</p>
        <h2 className="font-display text-3xl sm:text-4xl tracking-tight text-primary mb-8">How The Platform Works</h2>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {steps.map((step) => (
            <div
              key={step.title}
              className="card p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-[var(--shadow-lift)] hover:border-border-strong"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20 mb-5">
                <step.icon className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-primary mb-2">{step.title}</h3>
              <p className="text-sm text-secondary leading-relaxed">{step.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section
        className="rounded-2xl border border-accent/25 bg-accent/[0.06] p-6 sm:p-8 animate-fade-up"
        style={{ animationDelay: '160ms' }}
      >
        <div className="flex items-start gap-4">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent/15 text-accent ring-1 ring-inset ring-accent/25">
            <Landmark className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-primary mb-2">Built for Indian Employment Law</h3>
            <p className="text-secondary text-sm leading-relaxed">
              The LexJuris AI platform's underlying RAG architecture is strictly constrained to utilize Indian employment and workplace legislations, ensuring highly localized, accurate context generation rather than generalized international advice.
            </p>
          </div>
        </div>
      </section>
    </PublicPageLayout>
  );
};

export default Platform;
