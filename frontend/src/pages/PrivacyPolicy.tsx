import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';

const PrivacyPolicy: React.FC = () => {
  return (
    <PublicPageLayout 
      title="Privacy Policy" 
      description="Last updated: October 2026"
    >
      <div className="bg-[#1E293B] border border-[#334155] rounded-md p-6 sm:p-8 space-y-8">
        
        <section>
          <h2 className="text-xl font-bold text-white mb-3">1. Introduction</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            Welcome to LexJuris ("we," "our," or "us"). We are committed to protecting your personal information and your right to privacy. This Privacy Policy outlines how we collect, use, and protect your information when you use our platform.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">2. Information We Collect</h2>
          <div className="space-y-4 text-sm text-[#94A3B8] leading-relaxed">
            <p>
              <strong className="text-white">Account Information:</strong> When you register, we collect your full name, username, email address, date of birth, and an encrypted password.
            </p>
            <p>
              <strong className="text-white">Uploaded Documents:</strong> We temporarily store PDF documents that you explicitly upload to the platform for the purpose of Optical Character Recognition (OCR), text extraction, and compliance analysis.
            </p>
            <p>
              <strong className="text-white">Usage Data:</strong> We may collect standard session information, such as IP addresses and browser types, to maintain platform security and performance.
            </p>
          </div>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">3. How We Use Your Information</h2>
          <ul className="list-disc list-inside text-sm text-[#94A3B8] leading-relaxed space-y-2">
            <li>To create, authenticate, and manage your account.</li>
            <li>To process and analyze your uploaded employment contracts using AI.</li>
            <li>To generate and provide compliance reports and chat responses.</li>
            <li>To communicate with you regarding password resets or account recovery.</li>
          </ul>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">4. AI Processing & Third Parties</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            LexJuris utilizes external Large Language Models (LLMs) to perform its compliance analysis. When you analyze a document, extracted text segments from your uploaded documents are transmitted to these third-party AI providers (e.g., Google Gemini) to generate responses. We do not sell your personal data to third parties.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">5. Data Security</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            We implement standard organizational and technical security measures to protect your data, including hashed passwords and isolated user workspaces. However, no electronic transmission over the internet or information storage technology can be guaranteed to be 100% secure. You upload confidential documents at your own risk.
          </p>
        </section>

        <section>
          <h2 className="text-xl font-bold text-white mb-3">6. Your Rights</h2>
          <p className="text-[#94A3B8] text-sm leading-relaxed">
            You have the right to access the personal information we hold about you and to request that your personal information be corrected, updated, or deleted. You can manage your account details through the platform dashboard.
          </p>
        </section>
      </div>
    </PublicPageLayout>
  );
};

export default PrivacyPolicy;
