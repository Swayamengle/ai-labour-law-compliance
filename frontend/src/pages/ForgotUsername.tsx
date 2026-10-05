import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Scale, Loader2, AlertCircle, CheckCircle2, Home } from 'lucide-react';
import { authApi } from '../api/auth';

const ForgotUsername: React.FC = () => {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;

    setStatus('loading');
    setMessage('');

    try {
      const res = await authApi.forgotUsername(email.trim());
      setStatus('success');
      setMessage(res.message);
    } catch (err: any) {
      setStatus('error');
      setMessage('Failed to request username recovery. Please try again.');
    }
  };

  return (
    <div className="min-h-screen bg-[#0F172A] flex flex-col justify-center py-12 sm:px-6 lg:px-8 font-sans text-white relative selection:bg-accent/30 overflow-hidden">
      
      {/* Subtle Background Pattern & Glow */}
      <div className="absolute inset-0 opacity-[0.02] bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAiIGhlaWdodD0iMjAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGNpcmNsZSBjeD0iMiIgY3k9IjIiIHI9IjIiIGZpbGw9IiNmZmYiLz48L3N2Zz4=')] pointer-events-none"></div>
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-accent/5 rounded-full blur-[120px] pointer-events-none"></div>
      
      {/* Animated background elements simulating documents */}
      <style>{`
        @keyframes float-slow {
          0%, 100% { transform: translateY(0) rotate(-2deg); }
          50% { transform: translateY(-20px) rotate(1deg); }
        }
        @keyframes float-slow-reverse {
          0%, 100% { transform: translateY(0) rotate(2deg); }
          50% { transform: translateY(20px) rotate(-1deg); }
        }
      `}</style>
      <div className="hidden lg:block absolute -left-20 top-20 w-64 h-80 bg-[#1E293B]/30 border border-[#334155]/50 rounded-md backdrop-blur-sm animate-[float-slow_8s_ease-in-out_infinite] pointer-events-none">
        <div className="absolute top-8 left-6 w-1/2 h-2 bg-[#334155]/50 rounded-full"></div>
        <div className="absolute top-14 left-6 w-3/4 h-2 bg-[#334155]/50 rounded-full"></div>
        <div className="absolute top-20 left-6 w-2/3 h-2 bg-[#334155]/50 rounded-full"></div>
      </div>
      <div className="hidden lg:block absolute -right-20 bottom-20 w-72 h-96 bg-[#1E293B]/30 border border-[#334155]/50 rounded-md backdrop-blur-sm animate-[float-slow-reverse_9s_ease-in-out_infinite] pointer-events-none">
        <div className="absolute top-10 left-8 w-1/3 h-2 bg-[#334155]/50 rounded-full"></div>
        <div className="absolute top-16 left-8 w-4/5 h-2 bg-[#334155]/50 rounded-full"></div>
        <div className="absolute top-22 left-8 w-3/4 h-2 bg-[#334155]/50 rounded-full"></div>
        <div className="absolute top-32 left-8 w-full h-[1px] bg-[#334155]/50"></div>
        <div className="absolute bottom-10 right-8 w-1/4 h-8 border-2 border-[#334155]/50 rounded-sm"></div>
      </div>

      <Link 
        to="/" 
        className="absolute top-6 left-6 flex items-center gap-2 text-[#94A3B8] hover:text-white transition-colors bg-[#1E293B] px-3 py-2 rounded-sm shadow-sm border border-[#334155] z-10"
      >
        <Home className="w-4 h-4" />
        <span className="text-sm font-bold">Home</span>
      </Link>

      <div className="sm:mx-auto sm:w-full sm:max-w-md mt-8 sm:mt-0 relative z-10">
        <div className="flex justify-center items-center gap-2 text-white font-bold text-3xl mb-8">
          <div className="bg-[#F8FAFC] text-[#0F172A] p-1.5 rounded-sm"><Scale className="w-6 h-6" /></div>
          <span className="font-bold text-2xl tracking-tight text-white">LexJuris</span>
        </div>
        <h2 className="text-center text-3xl font-bold tracking-tight text-white">
          Recover Username
        </h2>
        <p className="mt-2 text-center text-sm font-medium text-[#94A3B8]">
          Remember your username?{' '}
          <Link to="/login" className="font-bold text-white hover:text-accent transition-colors underline underline-offset-4">
            Log in
          </Link>
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md relative z-10">
        <div className="bg-[#1E293B] py-8 px-4 shadow-2xl sm:rounded-md sm:px-10 border border-[#334155] transition-colors relative overflow-hidden">
          {status === 'success' ? (
            <div className="text-center relative z-10 animate-in fade-in zoom-in-95">
              <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-[#134E4A] mb-4">
                <CheckCircle2 className="h-6 w-6 text-[#2DD4BF]" />
              </div>
              <h3 className="text-lg font-bold text-white mb-2">Check your email</h3>
              <p className="text-sm font-medium text-[#94A3B8] mb-6">{message}</p>
              <Link
                to="/login"
                className="w-full flex justify-center py-3 px-4 border border-transparent rounded-sm shadow-[0_0_15px_rgba(20,184,166,0.2)] text-sm font-bold text-white bg-accent hover:bg-accent-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-accent focus:ring-offset-[#0F172A] transition-all"
              >
                Return to Login
              </Link>
            </div>
          ) : (
            <form className="space-y-6 relative z-10" onSubmit={handleSubmit}>
              {status === 'error' && (
                <div className="bg-[#7F1D1D]/30 border border-[#7F1D1D] text-[#FCA5A5] px-4 py-3 rounded-sm text-sm flex items-start gap-2 animate-in slide-in-from-top-2">
                  <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>{message}</span>
                </div>
              )}
              
              <div>
                <label htmlFor="email" className="block text-sm font-bold text-white">
                  Email address
                </label>
                <div className="mt-1">
                  <input
                    id="email"
                    name="email"
                    type="email"
                    autoComplete="email"
                    required
                    placeholder="Enter your registered email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="appearance-none block w-full px-3 py-2.5 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
                  />
                </div>
              </div>

              <div>
                <button
                  type="submit"
                  disabled={status === 'loading'}
                  className="w-full flex justify-center items-center gap-2 py-3 px-4 border border-transparent rounded-sm shadow-[0_0_15px_rgba(20,184,166,0.2)] text-sm font-bold text-white bg-accent hover:bg-accent-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-accent focus:ring-offset-[#0F172A] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  {status === 'loading' && <Loader2 className="w-4 h-4 animate-spin" />}
                  {status === 'loading' ? 'Sending...' : 'Recover Username'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

export default ForgotUsername;
