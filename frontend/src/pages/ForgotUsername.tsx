import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Scale, Loader2, AlertCircle, CheckCircle2, Home } from 'lucide-react';
import { authApi } from '../api/auth';
import { ThemeToggle } from '../components/layout/ThemeToggle';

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
    <div className="relative flex min-h-screen flex-col justify-center overflow-hidden bg-canvas py-10 font-sans text-primary selection:bg-accent/30 transition-colors duration-200 sm:px-6 sm:py-12 lg:px-8">

      <ThemeToggle className="absolute right-4 top-4 z-20 sm:right-6 sm:top-6" />

      {/* Backdrop: dot texture, teal glow, floating document motifs */}
      <div aria-hidden className="bg-dots-dark pointer-events-none absolute inset-0 opacity-0 dark:opacity-[0.08] [mask-image:radial-gradient(ellipse_75%_65%_at_50%_35%,black,transparent)]" />
      <div aria-hidden className="pointer-events-none absolute left-1/2 top-1/3 h-[700px] w-[700px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent/10 blur-[140px]" />
      <div aria-hidden className="pointer-events-none absolute -left-24 top-24 hidden lg:block">
        <div className="animate-float-slow relative h-80 w-64 rounded-xl border border-border bg-surface/60 shadow-2xl backdrop-blur-sm">
          <div className="absolute left-6 top-8 h-2 w-1/2 rounded-full bg-border-strong/60" />
          <div className="absolute left-6 top-14 h-2 w-3/4 rounded-full bg-border-strong/60" />
          <div className="absolute left-6 top-20 h-2 w-2/3 rounded-full bg-border-strong/60" />
          <div className="absolute left-6 top-28 h-2 w-5/6 rounded-full bg-accent/25" />
          <div className="absolute bottom-8 left-6 h-8 w-8 rounded-lg border-2 border-accent/30" />
        </div>
      </div>
      <div aria-hidden className="pointer-events-none absolute -right-24 bottom-24 hidden lg:block">
        <div className="animate-float relative h-96 w-72 rounded-xl border border-border bg-surface/60 shadow-2xl backdrop-blur-sm">
          <div className="absolute left-8 top-10 h-2 w-1/3 rounded-full bg-border-strong/60" />
          <div className="absolute left-8 top-16 h-2 w-4/5 rounded-full bg-border-strong/60" />
          <div className="absolute left-8 top-22 h-2 w-3/4 rounded-full bg-border-strong/60" />
          <div className="absolute left-8 top-32 h-px w-[calc(100%-4rem)] bg-border-strong/60" />
          <div className="absolute bottom-10 right-8 h-8 w-1/4 rounded-lg border-2 border-border-strong/60" />
        </div>
      </div>

      {/* Home navigation */}
      <Link
        to="/"
        className="absolute left-4 top-4 z-20 inline-flex items-center gap-2 rounded-xl border border-border bg-surface/80 px-3.5 py-2 text-sm font-semibold text-secondary backdrop-blur transition-all hover:border-border-strong hover:text-primary sm:left-6 sm:top-6"
      >
        <Home className="h-4 w-4" />
        Home
      </Link>

      <div className="relative z-10 mx-auto w-full max-w-md px-4 sm:px-0">
        <div className="animate-fade-up">
          <div className="mb-10 flex items-center justify-center gap-2.5">
            <div className="rounded-lg bg-primary p-1.5 text-canvas shadow-soft">
              <Scale className="h-6 w-6" />
            </div>
            <span className="text-2xl font-bold tracking-tight text-primary">LexJuris</span>
          </div>

          <p className="eyebrow mb-4 text-center text-accent">Account recovery</p>
          <h2 className="text-center font-display text-4xl tracking-tight text-primary sm:text-[2.75rem]">
            Recover username
          </h2>
          <p className="mt-3 text-center text-sm font-medium text-secondary">
            Remember your username?{' '}
            <Link to="/login" className="font-semibold text-primary underline decoration-accent/50 underline-offset-4 transition-colors hover:text-accent hover:decoration-accent">
              Log in
            </Link>
          </p>
        </div>

        <div className="card animate-fade-up mt-8 px-5 py-8 shadow-2xl sm:px-8" style={{ animationDelay: '120ms' }}>
          {status === 'success' ? (
            <div className="animate-fade-up text-center">
              <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-full border border-accent/25 bg-accent-light">
                <CheckCircle2 className="h-7 w-7 text-accent" />
              </div>
              <h3 className="mb-2 font-display text-2xl tracking-tight text-primary">Check your email</h3>
              <p className="mb-8 text-sm font-medium leading-relaxed text-secondary">{message}</p>
              <Link
                to="/login"
                className="btn-primary w-full px-4 py-3 text-sm"
              >
                Return to Login
              </Link>
            </div>
          ) : (
            <form className="space-y-6" onSubmit={handleSubmit}>
              {status === 'error' && (
                <div className="animate-fade-up flex items-start gap-2.5 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-700 dark:text-red-200">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#F87171]" />
                  <span>{message}</span>
                </div>
              )}

              <div>
                <label htmlFor="email" className="mb-2 block text-sm font-semibold text-primary">
                  Email address
                </label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  required
                  placeholder="Enter your registered email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="input px-4 py-3 text-sm"
                />
              </div>

              <div>
                <button
                  type="submit"
                  disabled={status === 'loading'}
                  className="btn-primary w-full px-4 py-3 text-sm"
                >
                  {status === 'loading' && <Loader2 className="h-4 w-4 animate-spin" />}
                  {status === 'loading' ? 'Sending...' : 'Recover Username'}
                </button>
              </div>
            </form>
          )}
        </div>

        <p className="mt-8 text-center text-xs font-medium text-neutral">
          <Link to="/terms-of-service" className="transition-colors hover:text-secondary">Terms of Service</Link>
          <span className="mx-2 text-border-strong">·</span>
          <Link to="/privacy-policy" className="transition-colors hover:text-secondary">Privacy Policy</Link>
        </p>
      </div>
    </div>
  );
};

export default ForgotUsername;
