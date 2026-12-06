import React, { useState } from 'react';
import { Link, useNavigate, Navigate } from 'react-router-dom';
import { Scale, Loader2, Eye, EyeOff, AlertCircle, Home } from 'lucide-react';
import { authApi } from '../api/auth';
import { useAuth } from '../context/AuthContext';
import { useTranslation } from '../hooks/useTranslation';
import { ThemeToggle } from '../components/layout/ThemeToggle';

const Login: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login, isAuthenticated } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();

  // Redirect if already logged in
  if (isAuthenticated) {
    return <Navigate to="/app" replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!username.trim() || !password) {
      setError(t('auth.requiredField') + ' - Username & Password');
      return;
    }

    setIsLoading(true);

    try {
      const response = await authApi.login(username.trim(), password);
      login(response.access_token);
      navigate('/app', { replace: true });
    } catch (err: any) {
      const status = err.response?.status;
      if (status === 401 || status === 404) {
        setError(t('auth.loginFailed'));
      } else if (!err.response) {
        setError(t('auth.somethingWentWrong'));
      } else {
        setError(t('auth.somethingWentWrong'));
      }
    } finally {
      setIsLoading(false);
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

          <p className="eyebrow mb-4 text-center text-accent">Secure sign in</p>
          <h2 className="text-center font-display text-4xl tracking-tight text-primary sm:text-[2.75rem]">
            Welcome back
          </h2>
          <p className="mt-3 text-center text-sm font-medium text-secondary">
            {t("auth.createAccount")}{' '}
            <Link to="/signup" className="font-semibold text-primary underline decoration-accent/50 underline-offset-4 transition-colors hover:text-accent hover:decoration-accent">
              {t("auth.register")}
            </Link>
          </p>
        </div>

        <div className="card animate-fade-up mt-8 px-5 py-8 shadow-2xl sm:px-8" style={{ animationDelay: '120ms' }}>
          <form className="space-y-6" onSubmit={handleSubmit}>
            {error && (
              <div className="animate-fade-up flex items-start gap-2.5 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-700 dark:text-red-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-500" />
                <span>{error}</span>
              </div>
            )}

            <div>
              <label htmlFor="username" className="mb-2 block text-sm font-semibold text-primary">
                {t("auth.username")}
              </label>
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                required
                placeholder={t("auth.username")}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="input px-4 py-3 text-sm"
              />
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between">
                <label htmlFor="password" className="block text-sm font-semibold text-primary">
                  {t("auth.password")}
                </label>
                <Link to="/forgot-password" className="text-sm font-semibold text-secondary transition-colors hover:text-accent">
                  {t("auth.forgotPassword")}
                </Link>
              </div>
              <div className="relative">
                <input
                  id="password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  placeholder={t("auth.password")}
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

            <div className="flex items-center">
              <input
                id="remember-me"
                name="remember-me"
                type="checkbox"
                className="h-4 w-4 rounded-md border-border-strong bg-surface text-accent focus:ring-accent/40"
              />
              <label htmlFor="remember-me" className="ml-2.5 block cursor-pointer text-sm font-medium text-secondary">
                Remember me
              </label>
            </div>

            <div>
              <button
                type="submit"
                disabled={isLoading}
                className="btn-primary w-full px-4 py-3 text-sm"
              >
                {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                {isLoading ? t("auth.signIn") + '...' : t("auth.signIn")}
              </button>
            </div>
          </form>
        </div>

        <p className="mt-8 text-center text-xs font-medium text-neutral">
          <Link to="/terms-of-service" className="transition-colors hover:text-primary">Terms of Service</Link>
          <span className="mx-2 text-border-strong">·</span>
          <Link to="/privacy-policy" className="transition-colors hover:text-primary">Privacy Policy</Link>
        </p>
      </div>
    </div>
  );
};

export default Login;
