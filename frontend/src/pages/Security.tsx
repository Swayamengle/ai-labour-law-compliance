import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { Lock, UserCheck, Shield, Database, ShieldAlert } from 'lucide-react';

const measures = [
  {
    icon: Lock,
    title: 'Secure Authentication',
    body: 'LexJuris uses standard, secure authentication protocols. Passwords are cryptographically hashed and never stored in plain text.',
  },
  {
    icon: UserCheck,
    title: 'Access Control',
    body: "Strict role-based access control (RBAC) and protected routing ensure that standard users cannot access administrative dashboards or other users' data.",
  },
  {
    icon: Database,
    title: 'Isolated Workspaces',
    body: "Each user's chats and documents are strictly isolated. The backend architecture enforces data separation at the database level.",
  },
  {
    icon: Shield,
    title: 'Document Handling',
    body: 'Uploaded PDFs are stored locally on the server backend to perform OCR and text extraction. File system access is highly restricted.',
  },
];

const Security: React.FC = () => {
  return (
    <PublicPageLayout
      title="Security & Data Handling"
      description="Learn about how LexJuris protects your account and handles your uploaded documents."
    >
      <section className="animate-fade-up" style={{ animationDelay: '80ms' }}>
        <p className="eyebrow text-accent mb-3">Protection</p>
        <h2 className="font-display text-3xl sm:text-4xl tracking-tight text-primary mb-8">Security Infrastructure</h2>

        <div className="grid sm:grid-cols-2 gap-5">
          {measures.map((measure) => (
            <div
              key={measure.title}
              className="card p-6 transition-all duration-300 hover:-translate-y-1 hover:shadow-[var(--shadow-lift)] hover:border-border-strong"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20 mb-5">
                <measure.icon className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-primary mb-2">{measure.title}</h3>
              <p className="text-sm text-secondary leading-relaxed">{measure.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section
        className="card p-6 sm:p-8 animate-fade-up"
        style={{ animationDelay: '160ms' }}
      >
        <div className="flex items-start gap-4">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-primary mb-3">Responsible AI Usage</h3>
            <p className="text-secondary text-sm leading-relaxed mb-4">
              LexJuris integrates with advanced large language models (such as Google Gemini) to perform complex analysis. When analyzing your contracts, text chunks extracted from your documents are securely transmitted to these external AI providers for processing.
            </p>
            <p className="text-secondary text-sm leading-relaxed">
              We recommend exercising caution when uploading documents containing highly sensitive personal identifiable information (PII) or confidential corporate secrets until you have reviewed our full Privacy Policy.
            </p>
          </div>
        </div>
      </section>
    </PublicPageLayout>
  );
};

export default Security;
