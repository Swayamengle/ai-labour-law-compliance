import React from 'react';
import PublicPageLayout from '../components/public/PublicPageLayout';
import { HelpCircle, FileQuestion, Settings, MessageSquare, LogIn } from 'lucide-react';
import { Link } from 'react-router-dom';

const faqs = [
  {
    icon: FileQuestion,
    question: 'What types of documents can I upload?',
    answer:
      'LexJuris currently supports standard PDF documents. It works best with employment contracts, offer letters, appointment letters, and non-disclosure agreements. Ensure your PDFs have clear text for the best OCR and extraction results.',
  },
  {
    icon: Settings,
    question: 'How do I reset my password or username?',
    answer:
      'If you have forgotten your password or username, use the "Forgot Password" or "Forgot Username" links on the Login page. A secure recovery link will be sent to the email address associated with your account.',
  },
  {
    icon: MessageSquare,
    question: 'How does the chat interface work?',
    answer:
      'Once you upload a document, you can chat with the AI about it. The AI uses the uploaded document as context to answer questions, highlight specific clauses, and generate compliance reports based on Indian employment and workplace laws.',
  },
];

const Support: React.FC = () => {
  return (
    <PublicPageLayout
      title="Help & Support"
      description="Find answers to common questions and learn how to use the LexJuris platform."
    >
      <section className="animate-fade-up" style={{ animationDelay: '80ms' }}>
        <p className="eyebrow text-accent mb-3">FAQ</p>
        <h2 className="font-display text-3xl sm:text-4xl tracking-tight text-primary mb-8">Frequently Asked Questions</h2>

        <div className="space-y-4">
          {faqs.map((faq) => (
            <div
              key={faq.question}
              className="card p-6 transition-all duration-300 hover:border-border-strong"
            >
              <h3 className="font-semibold text-primary mb-2.5 flex items-center gap-3">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent/10 text-accent ring-1 ring-inset ring-accent/20">
                  <faq.icon className="w-4 h-4" />
                </span>
                {faq.question}
              </h3>
              <p className="text-sm text-secondary leading-relaxed pl-12">{faq.answer}</p>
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
            <HelpCircle className="w-5 h-5" />
          </div>
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-primary mb-2">Need further assistance?</h3>
            <p className="text-secondary text-sm leading-relaxed mb-6">
              If you are experiencing technical difficulties, bugs, or have questions that aren't answered here, you can manage your account through the platform dashboard. Note: As this is an academic/research project, direct email support is currently not monitored 24/7.
            </p>
            <Link to="/login" className="btn-primary px-5 py-2.5 text-sm">
              <LogIn className="w-4 h-4" />
              Go to Login
            </Link>
          </div>
        </div>
      </section>
    </PublicPageLayout>
  );
};

export default Support;
