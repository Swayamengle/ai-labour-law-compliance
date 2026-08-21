import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Scale, FileSearch, ShieldCheck, Download, ArrowRight } from 'lucide-react';

const Home: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans text-slate-800">
      {/* Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 text-primary font-bold text-xl">
            <Scale className="w-6 h-6 text-accent" />
            <span>Legal AI</span>
          </div>
          <div>
            {isAuthenticated ? (
              <button 
                onClick={() => navigate('/app')}
                className="bg-accent hover:bg-accent-hover text-white px-5 py-2 rounded-md font-medium transition-colors"
              >
                Go to Application
              </button>
            ) : (
              <div className="space-x-4">
                <Link to="/login" className="text-slate-600 hover:text-slate-900 font-medium">Log in</Link>
                <Link to="/signup" className="bg-primary hover:bg-primary-light text-white px-5 py-2 rounded-md font-medium transition-colors">
                  Sign up
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1">
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 lg:py-32 text-center">
          <h1 className="text-4xl md:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 mb-6">
            AI-Powered Labour Law <br className="hidden sm:block" />
            <span className="text-accent">Compliance Assistant</span>
          </h1>
          <p className="mt-4 text-xl text-slate-600 max-w-2xl mx-auto mb-10">
            Upload employment agreements. Detect hidden risks. Ensure strict compliance with Indian Labour Laws in seconds.
          </p>
          <div className="flex justify-center gap-4">
            <button 
              onClick={() => navigate(isAuthenticated ? '/app' : '/signup')}
              className="bg-accent hover:bg-accent-hover text-white px-8 py-3 rounded-lg text-lg font-semibold flex items-center gap-2 shadow-lg shadow-blue-500/30 transition-all hover:-translate-y-0.5"
            >
              Start Chatting <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        </section>

        {/* Features Section */}
        <section className="bg-white py-20 border-t border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-3xl font-bold text-center text-slate-900 mb-16">How it Works</h2>
            <div className="grid md:grid-cols-3 gap-12">
              <div className="text-center">
                <div className="bg-blue-50 w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6 text-accent">
                  <FileSearch className="w-8 h-8" />
                </div>
                <h3 className="text-xl font-bold mb-3 text-slate-800">1. Upload & Analyze</h3>
                <p className="text-slate-600 leading-relaxed">
                  Upload any employment contract or offer letter. Our system securely extracts and processes the legal text.
                </p>
              </div>
              <div className="text-center">
                <div className="bg-blue-50 w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6 text-accent">
                  <ShieldCheck className="w-8 h-8" />
                </div>
                <h3 className="text-xl font-bold mb-3 text-slate-800">2. Ensure Compliance</h3>
                <p className="text-slate-600 leading-relaxed">
                  Identify potentially non-compliant clauses and missing statutory requirements under Indian Labour Law.
                </p>
              </div>
              <div className="text-center">
                <div className="bg-blue-50 w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-6 text-accent">
                  <Download className="w-8 h-8" />
                </div>
                <h3 className="text-xl font-bold mb-3 text-slate-800">3. Generate Reports</h3>
                <p className="text-slate-600 leading-relaxed">
                  Export a comprehensive, structured PDF compliance report backed by verified legal citations.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="bg-slate-900 py-12 border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center text-slate-400">
          <div className="flex justify-center items-center gap-2 mb-6 text-slate-300">
            <Scale className="w-5 h-5" />
            <span className="font-semibold tracking-wide">Legal AI</span>
          </div>
          <p className="text-sm mb-4">
            Disclaimer: This application uses artificial intelligence to analyze documents based on Indian Labour Laws. 
            It is provided for informational and educational purposes only and does not constitute formal legal advice.
          </p>
          <p className="text-sm">
            &copy; {new Date().getFullYear()} Legal AI Project.
          </p>
        </div>
      </footer>
    </div>
  );
};

export default Home;
