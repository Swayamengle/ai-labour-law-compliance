import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { AlertCircle, FileCheck, BrainCircuit, Library, BookOpenCheck } from 'lucide-react';

const features = [
  {
    icon: BrainCircuit,
    title: 'Risk Identification Engine',
    body: 'The AI identifies problematic clauses, such as overly broad non-competes, unreasonable notice periods, unfair termination policies, and missing statutory obligations, flagging them for manual review.',
  },
  {
    icon: Library,
    title: 'Grounded Context Retrieval',
    body: 'Rather than relying on generalized LLM knowledge, LexJuris retrieves specific chunks of legal text related to the contract clause before generating an analysis, drastically reducing hallucinations.',
  },
  {
    icon: AlertCircle,
    title: 'Explainable Findings',
    body: (
      <>
        Every identified risk is accompanied by an explanation. The platform tells you not only <em>what</em> is potentially non-compliant, but <em>why</em>, citing the relevant legal context.
      </>
    ),
  },
  {
    icon: FileCheck,
    title: 'Structured Reporting',
    body: 'Compliance analyses can be viewed in a conversational interface or compiled into a structured compliance report detailing the overall risk posture of the document.',
  },
];

const Compliance: React.FC = () => {
  return (
    <PublicPageLayout
      title="Compliance Analysis"
      description="Understand how LexJuris identifies risks and generates explainable compliance reports."
    >
      <section
        className="card p-6 sm:p-10 animate-fade-up"
        style={{ animationDelay: '80ms' }}
      >
        <div className="flex items-start gap-4 mb-6">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20">
            <BookOpenCheck className="w-5 h-5" />
          </div>
          <div>
            <p className="eyebrow text-accent mb-2">Legal grounding</p>
            <h2 className="font-display text-2xl sm:text-3xl tracking-tight text-primary">Indian Employment Law Context</h2>
          </div>
        </div>
        <p className="text-secondary leading-relaxed">
          LexJuris evaluates employment contracts strictly against Indian employment and workplace laws. The platform leverages a specialized knowledge base of statutes, including but not limited to the Industrial Disputes Act, the Shops and Establishments Act, and various State-specific regulations to ensure relevant compliance checking.
        </p>
      </section>

      <section className="animate-fade-up" style={{ animationDelay: '160ms' }}>
        <p className="eyebrow text-accent mb-3">Capabilities</p>
        <h2 className="font-display text-3xl sm:text-4xl tracking-tight text-primary mb-8">Core Compliance Features</h2>

        <div className="grid sm:grid-cols-2 gap-5">
          {features.map((feature) => (
            <div
              key={feature.title}
              className="card p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-[var(--shadow-lift)] hover:border-border-strong"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20 mb-5">
                <feature.icon className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-primary mb-2">{feature.title}</h3>
              <p className="text-sm text-secondary leading-relaxed">{feature.body}</p>
            </div>
          ))}
        </div>
      </section>
    </PublicPageLayout>
  );
};

export default Compliance;
