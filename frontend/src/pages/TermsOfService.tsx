import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { AlertTriangle } from 'lucide-react';

const toc = [
  { id: 'terms-1', label: '1. Agreement to Terms' },
  { id: 'terms-2', label: '2. Important Legal Disclaimer' },
  { id: 'terms-3', label: '3. Platform Usage' },
  { id: 'terms-4', label: '4. Document Uploads & User Content' },
  { id: 'terms-5', label: '5. Limitations of Liability' },
  { id: 'terms-6', label: '6. Termination' },
];

const TermsOfService: React.FC = () => {
  return (
    <PublicPageLayout
      title="Terms of Service"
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
        <section id="terms-1" className="scroll-mt-24">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">1. Agreement to Terms</h2>
          <p className="text-secondary text-sm leading-7">
            By accessing or using LexJuris, you agree to be bound by these Terms of Service. If you disagree with any part of the terms, you may not access the platform.
          </p>
        </section>

        <section id="terms-2" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">2. Important Legal Disclaimer</h2>
          <div className="rounded-2xl border border-red-500/25 bg-red-500/[0.07] p-5 sm:p-6">
            <div className="flex items-start gap-3.5">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-red-500/15 text-red-300 ring-1 ring-inset ring-red-500/25">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <p className="text-[#FCA5A5] text-sm leading-7 font-semibold">
                LexJuris is an AI-powered assistive tool designed to aid in the analysis of employment documents based on Indian employment and workplace laws. It is NOT a replacement for professional legal advice, formal advocate representation, or binding legal counsel. The AI-generated analysis may contain errors, inaccuracies, or incomplete information. You should independently verify all compliance findings before taking any legal or business action.
              </p>
            </div>
          </div>
        </section>

        <section id="terms-3" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">3. Platform Usage</h2>
          <ul className="list-disc pl-5 text-sm text-secondary leading-7 space-y-2.5 marker:text-accent">
            <li>You must be at least 18 years old to use this platform.</li>
            <li>You are responsible for maintaining the confidentiality of your account credentials.</li>
            <li>You agree not to share your account with third parties.</li>
          </ul>
        </section>

        <section id="terms-4" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">4. Document Uploads & User Content</h2>
          <p className="text-secondary text-sm leading-7 mb-4">
            You retain all rights to any documents you upload. However, by uploading documents, you grant LexJuris a temporary license to process, extract text from, and transmit necessary portions of that text to our third-party AI providers for the sole purpose of providing the compliance analysis service to you.
          </p>
          <p className="text-secondary text-sm leading-7">
            You are strictly prohibited from uploading:
          </p>
          <ul className="list-disc pl-5 text-sm text-secondary leading-7 space-y-2.5 mt-3 marker:text-accent">
            <li>Documents containing illegal material or content that violates intellectual property rights.</li>
            <li>Malicious files, viruses, or code designed to disrupt the platform.</li>
            <li>Highly sensitive classified government documents or restricted corporate secrets where transmission to third-party LLMs would constitute a breach of contract or law.</li>
          </ul>
        </section>

        <section id="terms-5" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">5. Limitations of Liability</h2>
          <p className="text-secondary text-sm leading-7">
            In no event shall LexJuris, its creators, or its affiliates be liable for any indirect, incidental, special, consequential, or punitive damages, including without limitation, loss of profits, data, use, goodwill, or other intangible losses, resulting from your access to or use of or inability to access or use the platform, or any reliance placed on the AI-generated compliance reports.
          </p>
        </section>

        <section id="terms-6" className="scroll-mt-24 border-t border-border mt-10 pt-10">
          <h2 className="font-display text-xl sm:text-2xl tracking-tight text-primary mb-4">6. Termination</h2>
          <p className="text-secondary text-sm leading-7">
            We may terminate or suspend your account immediately, without prior notice or liability, for any reason whatsoever, including without limitation if you breach the Terms. Upon termination, your right to use the platform will immediately cease.
          </p>
        </section>
      </article>
    </PublicPageLayout>
  );
};

export default TermsOfService;
