import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';

const toc = [
  { id: 'privacy-1', label: '1. Introduction' },
  { id: 'privacy-2', label: '2. Information We Collect' },
  { id: 'privacy-3', label: '3. How We Use Your Information' },
  { id: 'privacy-4', label: '4. AI Processing & Third Parties' },
  { id: 'privacy-5', label: '5. Data Security' },
  { id: 'privacy-6', label: '6. Your Rights' },
];

const PrivacyPolicy: React.FC = () => {
  return (
    <PublicPageLayout
      title="Privacy Policy"
      description="Last updated: October 2026"
    >
      {/* Mini table of contents */}
      <nav aria-label="On this page" className="animate-fade-up" style={{ animationDelay: '80ms' }}>
        <p className="eyebrow text-neutral mb-4">On this page</p>
        <div className="flex flex-wrap gap-2.5">
          {toc.map((item) => (
            <a
              key={item.id}
              href={`#${item.id}`}
              className="rounded-full border border-border bg-surface/80 px-4 py-1.5 text-xs font-semibold text-secondary transition-colors hover:text-accent hover:border-accent/40"
            >
              {item.label}
            </a>
          ))}
        </div>
      </nav>

      <article
        className="card p-6 sm:p-10 animate-fade-up"
        style={{ animationDelay: '160ms' }}
      >
        <section id="privacy-1" className="scroll-mt-24">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">1. Introduction</h2>
          <p className="text-secondary text-sm leading-7">
            Welcome to LexJuris ("we," "our," or "us"). We are committed to protecting your personal information and your right to privacy. This Privacy Policy outlines how we collect, use, and protect your information when you use our platform.
          </p>
        </section>

        <section id="privacy-2" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">2. Information We Collect</h2>
          <div className="space-y-4 text-sm text-secondary leading-7">
            <p>
              <strong className="text-primary font-semibold">Account Information:</strong> When you register, we collect your full name, username, email address, date of birth, and an encrypted password.
            </p>
            <p>
              <strong className="text-primary font-semibold">Uploaded Documents:</strong> We temporarily store PDF documents that you explicitly upload to the platform for the purpose of Optical Character Recognition (OCR), text extraction, and compliance analysis.
            </p>
            <p>
              <strong className="text-primary font-semibold">Usage Data:</strong> We may collect standard session information, such as IP addresses and browser types, to maintain platform security and performance.
            </p>
          </div>
        </section>

        <section id="privacy-3" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">3. How We Use Your Information</h2>
          <ul className="list-disc pl-5 text-sm text-secondary leading-7 space-y-2.5 marker:text-accent">
            <li>To create, authenticate, and manage your account.</li>
            <li>To process and analyze your uploaded employment contracts using AI.</li>
            <li>To generate and provide compliance reports and chat responses.</li>
            <li>To communicate with you regarding password resets or account recovery.</li>
          </ul>
        </section>

        <section id="privacy-4" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">4. AI Processing & Third Parties</h2>
          <p className="text-secondary text-sm leading-7">
            LexJuris utilizes external Large Language Models (LLMs) to perform its compliance analysis. When you analyze a document, extracted text segments from your uploaded documents are transmitted to these third-party AI providers (e.g., Google Gemini) to generate responses. We do not sell your personal data to third parties.
          </p>
        </section>

        <section id="privacy-5" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">5. Data Security</h2>
          <p className="text-secondary text-sm leading-7">
            We implement standard organizational and technical security measures to protect your data, including hashed passwords and isolated user workspaces. However, no electronic transmission over the internet or information storage technology can be guaranteed to be 100% secure. You upload confidential documents at your own risk.
          </p>
        </section>

        <section id="privacy-6" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">6. Your Rights</h2>
          <p className="text-secondary text-sm leading-7">
            You have the right to access the personal information we hold about you and to request that your personal information be corrected, updated, or deleted. You can manage your account details through the platform dashboard.
          </p>
        </section>
      </article>
    </PublicPageLayout>
  );
};

export default PrivacyPolicy;
