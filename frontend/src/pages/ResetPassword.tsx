import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Scale, Loader2, AlertCircle, EyeOff, Eye, Home } from 'lucide-react';
import { authApi } from '../api/auth';
import { ThemeToggle } from '../components/layout/ThemeToggle';

const ResetPassword: React.FC = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');

  const navigate = useNavigate();

  useEffect(() => {
    if (!token) {
      setStatus('error');
      setMessage('Invalid or missing password reset token.');
    }
  }, [token]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;

    if (password.length < 4) {
      setStatus('error');
      setMessage('Password must be at least 4 characters long.');
      return;
    }

    if (password !== confirmPassword) {
      setStatus('error');
      setMessage('Passwords do not match.');
      return;
    }

    setStatus('loading');
    setMessage('');

    try {
      await authApi.resetPassword(token, password);
      navigate('/login', { state: { message: 'Password reset successfully. Please log in with your new password.' }, replace: true });
    } catch (err: any) {
      setStatus('error');
      setMessage(err.response?.data?.detail || 'Failed to reset password. The link may have expired.');
    }
  };

  const PageLayout = ({ children }: { children: React.ReactNode }) => (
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
        {children}
      </div>
    </div>
  );

  if (!token) {
    return (
      <PageLayout>
        <div className="card animate-fade-up px-5 py-10 text-center shadow-2xl sm:px-10">
          <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-full border border-[#F87171]/25 bg-[#F87171]/10">
            <AlertCircle className="h-7 w-7 text-[#F87171]" />
          </div>
          <h3 className="mb-2 font-display text-2xl tracking-tight text-primary">Invalid reset link</h3>
          <p className="mb-8 text-sm font-medium leading-relaxed text-secondary">{message}</p>
          <Link to="/forgot-password" className="font-semibold text-primary underline decoration-accent/50 underline-offset-4 transition-colors hover:text-accent hover:decoration-accent">
            Request a new password reset link
          </Link>
        </div>
        <p className="mt-8 text-center text-xs font-medium text-neutral">
          <Link to="/terms-of-service" className="transition-colors hover:text-secondary">Terms of Service</Link>
          <span className="mx-2 text-border-strong">·</span>
          <Link to="/privacy-policy" className="transition-colors hover:text-secondary">Privacy Policy</Link>
        </p>
      </PageLayout>
    );
  }

  return (
    <PageLayout>
      <div className="animate-fade-up">
        <div className="mb-10 flex items-center justify-center gap-2.5">
          <div className="rounded-lg bg-primary p-1.5 text-canvas shadow-soft">
            <Scale className="h-6 w-6" />
          </div>
          <span className="text-2xl font-bold tracking-tight text-primary">LexJuris</span>
        </div>

        <p className="eyebrow mb-4 text-center text-accent">Account recovery</p>
        <h2 className="text-center font-display text-4xl tracking-tight text-primary sm:text-[2.75rem]">
          Create new password
        </h2>
      </div>

      <div className="card animate-fade-up mt-8 px-5 py-8 shadow-2xl sm:px-8" style={{ animationDelay: '120ms' }}>
        <form className="space-y-6" onSubmit={handleSubmit}>
          {status === 'error' && (
            <div className="animate-fade-up flex items-start gap-2.5 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-700 dark:text-red-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#F87171]" />
              <span>{message}</span>
            </div>
          )}

          <div>
            <label htmlFor="password" className="mb-2 block text-sm font-semibold text-primary">
              New Password
            </label>
            <div className="relative">
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                required
                placeholder="Enter new password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input py-3 pl-4 pr-12 text-sm"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="absolute inset-y-0 right-0 flex items-center pr-1"
              >
                <span className="rounded-lg p-2.5 text-neutral transition-colors hover:bg-surface-inactive hover:text-primary">
                  {showPassword ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                </span>
              </button>
            </div>
          </div>

          <div>
            <label htmlFor="confirmPassword" className="mb-2 block text-sm font-semibold text-primary">
              Confirm New Password
            </label>
            <div className="relative">
              <input
                id="confirmPassword"
                name="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                required
                placeholder="Re-enter new password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="input py-3 pl-4 pr-12 text-sm"
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                aria-label={showConfirmPassword ? "Hide password" : "Show password"}
                className="absolute inset-y-0 right-0 flex items-center pr-1"
              >
                <span className="rounded-lg p-2.5 text-neutral transition-colors hover:bg-surface-inactive hover:text-primary">
                  {showConfirmPassword ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                </span>
              </button>
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={status === 'loading'}
              className="btn-primary w-full px-4 py-3 text-sm"
            >
              {status === 'loading' && <Loader2 className="h-4 w-4 animate-spin" />}
              {status === 'loading' ? 'Resetting...' : 'Reset Password'}
            </button>
          </div>
        </form>
      </div>

      <p className="mt-8 text-center text-xs font-medium text-neutral">
        <Link to="/terms-of-service" className="transition-colors hover:text-secondary">Terms of Service</Link>
        <span className="mx-2 text-border-strong">·</span>
        <Link to="/privacy-policy" className="transition-colors hover:text-secondary">Privacy Policy</Link>
      </p>
    </PageLayout>
  );
};

export default ResetPassword;
