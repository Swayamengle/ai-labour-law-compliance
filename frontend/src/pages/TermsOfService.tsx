import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';

const TermsOfService: React.FC = () => {
  return (
    <PublicPageLayout 
      title="Terms of Service" 
      description="Last updated: October 2026"
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md p-6 sm:p-8 space-y-8">
        
        <section>
          <h2 className="text-xl font-bold text-white mb-3">1. Agreement to Terms</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            By accessing or using LexJuris, you agree to be bound by these Terms of Service. If you disagree with any part of the terms, you may not access the platform.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">2. Important Legal Disclaimer</h2>
          <div className="bg-[#7F1D1D]/20 border border-[#7F1D1D] p-4 rounded-sm">
            <p className="text-[#FCA5A5] text-sm leading-relaxed font-bold">
              LexJuris is an AI-powered assistive tool designed to aid in the analysis of employment documents based on Indian employment and workplace laws. It is NOT a replacement for professional legal advice, formal advocate representation, or binding legal counsel. The AI-generated analysis may contain errors, inaccuracies, or incomplete information. You should independently verify all compliance findings before taking any legal or business action.
            </p>
          </div>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">3. Platform Usage</h2>
          <ul className="list-disc list-inside text-sm text-[#94A3B8] leading-relaxed space-y-2">
            <li>You must be at least 18 years old to use this platform.</li>
            <li>You are responsible for maintaining the confidentiality of your account credentials.</li>
            <li>You agree not to share your account with third parties.</li>
          </ul>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">4. Document Uploads & User Content</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed mb-4">
            You retain all rights to any documents you upload. However, by uploading documents, you grant LexJuris a temporary license to process, extract text from, and transmit necessary portions of that text to our third-party AI providers for the sole purpose of providing the compliance analysis service to you.
          </p>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            You are strictly prohibited from uploading:
          </p>
          <ul className="list-disc list-inside text-sm text-[#94A3B8] leading-relaxed space-y-2 mt-2">
            <li>Documents containing illegal material or content that violates intellectual property rights.</li>
            <li>Malicious files, viruses, or code designed to disrupt the platform.</li>
            <li>Highly sensitive classified government documents or restricted corporate secrets where transmission to third-party LLMs would constitute a breach of contract or law.</li>
          </ul>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">5. Limitations of Liability</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            In no event shall LexJuris, its creators, or its affiliates be liable for any indirect, incidental, special, consequential, or punitive damages, including without limitation, loss of profits, data, use, goodwill, or other intangible losses, resulting from your access to or use of or inability to access or use the platform, or any reliance placed on the AI-generated compliance reports.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">6. Termination</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            We may terminate or suspend your account immediately, without prior notice or liability, for any reason whatsoever, including without limitation if you breach the Terms. Upon termination, your right to use the platform will immediately cease.
          </p>
        </section>
      </div>
    </PublicPageLayout>
  );
};

export default TermsOfService;
