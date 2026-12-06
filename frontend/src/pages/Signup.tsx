import React, { useState } from 'react';
import { Link, useNavigate, Navigate } from 'react-router-dom';
import { Scale, Loader2, Eye, EyeOff, AlertCircle, Home, Check } from 'lucide-react';
import { authApi } from '../api/auth';
import { useAuth } from '../context/AuthContext';
import { useTranslation } from '../hooks/useTranslation';
import { ThemeToggle } from '../components/layout/ThemeToggle';

const AuthBackdrop: React.FC = () => (
  <>
    {/* Dot texture + teal glow */}
    <div aria-hidden className="bg-dots-dark pointer-events-none absolute inset-0 opacity-0 dark:opacity-[0.08] [mask-image:radial-gradient(ellipse_75%_65%_at_50%_35%,black,transparent)]" />
    <div aria-hidden className="pointer-events-none absolute left-1/2 top-1/3 h-[700px] w-[700px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent/10 blur-[140px]" />

    {/* Floating document motifs */}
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
  </>
);

const HomeLink: React.FC = () => (
  <Link
    to="/"
    className="absolute left-4 top-4 z-20 inline-flex items-center gap-2 rounded-xl border border-border bg-surface/80 px-3.5 py-2 text-sm font-semibold text-secondary backdrop-blur transition-all hover:border-border-strong hover:text-primary sm:left-6 sm:top-6"
  >
    <Home className="h-4 w-4" />
    Home
  </Link>
);

const LogoLockup: React.FC = () => (
  <div className="mb-10 flex items-center justify-center gap-2.5">
    <div className="rounded-lg bg-primary p-1.5 text-canvas shadow-soft">
      <Scale className="h-6 w-6" />
    </div>
    <span className="text-2xl font-bold tracking-tight text-primary">LexJuris</span>
  </div>
);

const PageFooter: React.FC = () => (
  <p className="mt-8 text-center text-xs font-medium text-neutral">
    <Link to="/terms-of-service" className="transition-colors hover:text-secondary">Terms of Service</Link>
    <span className="mx-2 text-border-strong">·</span>
    <Link to="/privacy-policy" className="transition-colors hover:text-secondary">Privacy Policy</Link>
  </p>
);

const PageLayout = ({ children, isTerms = false }: { children: React.ReactNode, isTerms?: boolean }) => {
  const { t } = useTranslation();
  return (
    <div className="relative flex min-h-screen flex-col justify-center overflow-hidden bg-canvas py-10 font-sans text-primary selection:bg-accent/30 transition-colors duration-200 sm:px-6 sm:py-12 lg:px-8">

      <ThemeToggle className="absolute right-4 top-4 z-20 sm:right-6 sm:top-6" />
      <AuthBackdrop />
      <HomeLink />

      <div className={`relative z-10 mx-auto w-full px-4 sm:px-0 ${isTerms ? 'max-w-3xl' : 'max-w-md'}`}>
        <div className="animate-fade-up">
          <LogoLockup />

          {!isTerms && (
            <>
              <p className="eyebrow mb-4 text-center text-accent">Create your account</p>
              <h2 className="text-center font-display text-4xl tracking-tight text-primary sm:text-[2.75rem]">{t("auth.createAccount")}</h2>
              <p className="mt-3 text-center text-sm font-medium text-secondary">
                Already have an account?{' '}
                <Link to="/login" className="font-semibold text-primary underline decoration-accent/50 underline-offset-4 transition-colors hover:text-accent hover:decoration-accent">
                  {t("auth.login")}
                </Link>
              </p>
            </>
          )}
        </div>

        {children}
        <PageFooter />
      </div>
    </div>
  );
};

const Signup: React.FC = () => {
  const { t } = useTranslation();
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [dob, setDob] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  // Terms State
  const [showTerms, setShowTerms] = useState(false);
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [pendingCredentials, setPendingCredentials] = useState<{username: string, password: string} | null>(null);

  const { isAuthenticated, login } = useAuth();
  const navigate = useNavigate();

  // Redirect if already logged in
  if (isAuthenticated) {
    return <Navigate to="/app" replace />;
  }

  const today = new Date();
  const maxDate = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;

  const validateForm = () => {
    if (!fullName.trim()) {
      setError('Full Name is required.');
      return false;
    }

    // Username validation
    const usernameRegex = /^[A-Za-z0-9_]{3,20}$/;
    if (!usernameRegex.test(username)) {
      setError('Username must be 3-20 characters long and can only contain letters, numbers, and underscores.');
      return false;
    }

    // Email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email.trim())) {
      setError('Enter a valid email address.');
      return false;
    }
    if (email.includes(' ')) {
      setError('Email cannot contain spaces.');
      return false;
    }

    if (!password) {
      setError('Password is required.');
      return false;
    }
    if (password.length < 4) {
      setError('Password must be at least 4 characters long.');
      return false;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return false;
    }

    if (!dob) {
      setError('Date of birth is required.');
      return false;
    }

    if (dob > maxDate) {
      setError('Date of birth cannot be in the future.');
      return false;
    }
    if (dob < "1900-01-01") {
      setError('Date of birth cannot be earlier than January 1, 1900.');
      return false;
    }

    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!validateForm()) {
      return;
    }

    setIsLoading(true);

    try {
      await authApi.register(fullName.trim(), username, email.trim(), password, dob);

      setPendingCredentials({ username, password });
      setShowTerms(true);
      setIsLoading(false);
    } catch (err: any) {
      const status = err.response?.status;
      const detail = err.response?.data?.detail;

      if (status === 409 || (status === 400 && detail?.toLowerCase().includes('already registered'))) {
        if (detail?.toLowerCase().includes('username')) {
          setError('This username is already taken. Please choose another.');
        } else {
          setError('An account with this email already exists.');
        }
      } else if (status === 422) {
        setError('Please check the information you entered.');
      } else if (status === 500) {
        setError('Something went wrong on the server. Please try again.');
      } else if (!err.response) {
        setError('Unable to connect to the server. Make sure the backend is running.');
      } else {
        setError(detail || 'Failed to create account. Please try again.');
      }
      setIsLoading(false);
    }
  };

  const handleTermsContinue = async () => {
    if (!termsAccepted || !pendingCredentials) return;

    setIsLoading(true);
    setError('');

    try {
      const loginResponse = await authApi.login(pendingCredentials.username, pendingCredentials.password);
      login(loginResponse.access_token);
      navigate('/app', { replace: true });
    } catch (loginErr) {
      navigate('/login', { state: { message: 'Account created! Please log in.' }, replace: true });
    } finally {
      setIsLoading(false);
    }
  };

  if (showTerms) {
    return (
      <PageLayout isTerms={true}>
        <div className="card animate-fade-up mt-8 px-5 py-8 shadow-2xl sm:px-10" style={{ animationDelay: '120ms' }}>
          <p className="eyebrow mb-3 text-accent">Legal agreement</p>
          <h2 className="mb-2 font-display text-3xl tracking-tight text-primary">Terms &amp; Conditions</h2>
          <p className="mb-6 font-medium text-secondary">Before continuing to LexJuris AI, please review and confirm the following.</p>

          <div className="custom-scrollbar mb-8 max-h-[50vh] space-y-6 overflow-y-auto pr-4 text-sm">
            <style>{`
              .custom-scrollbar::-webkit-scrollbar { width: 6px; }
              .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
              .custom-scrollbar::-webkit-scrollbar-thumb { background-color: #334155; border-radius: 9999px; }
              .custom-scrollbar::-webkit-scrollbar-thumb:hover { background-color: #475569; }
            `}</style>
            {[
              { t: "1. AGE REQUIREMENT", d: "I confirm that I am at least 14 years old and am legally permitted to use LexJuris AI under the laws applicable to me." },
              { t: "2. LEGAL AI DISCLAIMER", d: "I understand that LexJuris AI can make mistakes. Its responses and compliance analyses are AI-generated and are provided for informational and preliminary review purposes only." },
              { t: "3. PROFESSIONAL LEGAL ADVICE", d: "I understand that LexJuris AI does not replace a qualified lawyer or other legal professional, and I should seek professional legal advice for important legal decisions." },
              { t: "4. ACCURACY OF INFORMATION", d: "I agree to provide accurate information when creating and using my account and understand that the quality of an analysis may depend on the information and documents I provide." },
              { t: "5. DOCUMENT AUTHORIZATION", d: "I confirm that I have the right or necessary permission to upload and analyze any employment contract or other document that I provide to LexJuris AI." },
              { t: "6. CONFIDENTIAL INFORMATION", d: "I understand that I should exercise appropriate care before uploading highly sensitive, confidential, or personal information and should only upload information that I am authorized to use." },
              { t: "7. AI-GENERATED RESULTS", d: "I understand that AI-generated answers, classifications, recommendations, citations, and compliance assessments may contain errors, omissions, or outdated information and should be independently verified when necessary." },
              { t: "8. RESPONSIBLE USE", d: "I agree to use LexJuris AI lawfully and responsibly and not to use the platform for unlawful, fraudulent, abusive, or harmful purposes." },
              { t: "9. ACCEPTANCE OF TERMS", d: "By continuing, I confirm that I have read and understood these terms and agree to use LexJuris AI in accordance with the applicable Terms & Conditions and Privacy Policy." }
            ].map((term, i) => (
              <div key={i}>
                <h3 className="mb-1 font-bold text-primary">{term.t}</h3>
                <p className="leading-relaxed text-secondary">{term.d}</p>
              </div>
            ))}
          </div>

          <div className="flex flex-col items-start justify-between gap-6 border-t border-border-strong/60 pt-6 sm:flex-row sm:items-center">
            <label className="group flex cursor-pointer items-center gap-3">
              <div className={`flex h-5 w-5 items-center justify-center rounded-md border transition-colors ${termsAccepted ? 'border-[#10B981] bg-[#10B981]' : 'border-border-strong bg-surface group-hover:border-accent'}`}>
                {termsAccepted && <Check className="h-3.5 w-3.5 text-white" />}
              </div>
              <input
                type="checkbox"
                className="hidden"
                checked={termsAccepted}
                onChange={() => setTermsAccepted(!termsAccepted)}
              />
              <span className="select-none text-sm font-semibold text-primary transition-colors group-hover:text-accent">I have read and agree to the Terms &amp; Conditions.</span>
            </label>

            <button
              onClick={handleTermsContinue}
              disabled={!termsAccepted || isLoading}
              className={`flex shrink-0 items-center gap-2 rounded-xl px-8 py-3 text-sm font-bold transition-all ${
                termsAccepted && !isLoading
                  ? 'bg-[#10B981] text-white shadow-[0_0_18px_rgba(16,185,129,0.35)] hover:bg-[#059669]'
                  : 'cursor-not-allowed border border-[#475569] bg-border-strong/60 text-secondary'
              }`}
            >
              {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              CONTINUE
            </button>
          </div>
          {error && (
            <div className="animate-fade-up mt-4 flex items-start gap-2.5 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-700 dark:text-red-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#F87171]" />
              <span>{error}</span>
            </div>
          )}
        </div>
      </PageLayout>
    );
  }

  return (
    <PageLayout>
      <div className="card animate-fade-up mt-8 px-5 py-8 shadow-2xl sm:px-8" style={{ animationDelay: '120ms' }}>
        <form className="space-y-5" onSubmit={handleSubmit} noValidate autoComplete="off">
          {error && (
            <div className="animate-fade-up flex items-start gap-2.5 rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-700 dark:text-red-200">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#F87171]" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label htmlFor="register-fullName" className="mb-2 block text-sm font-semibold text-primary">{t("auth.fullName")}</label>
            <input
              id="register-fullName"
              name="register-fullName"
              type="text"
              autoComplete="name"
              required
              maxLength={256}
              placeholder={t("auth.fullName")}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="input px-4 py-3 text-sm"
            />
          </div>

          <div>
            <label htmlFor="register-username" className="mb-2 block text-sm font-semibold text-primary">{t("auth.username")}</label>
            <input
              id="register-username"
              name="register-username"
              type="text"
              autoComplete="username"
              required
              placeholder={t("auth.username")}
              value={username}
              onChange={(e) => {
                const val = e.target.value.replace(/[^A-Za-z0-9_]/g, '');
                setUsername(val);
              }}
              className="input px-4 py-3 text-sm"
            />
            <p className="mt-1.5 text-xs font-medium text-neutral">
              3–20 characters • letters, numbers and _ only • no spaces
            </p>
          </div>

          <div>
            <label htmlFor="register-email" className="mb-2 block text-sm font-semibold text-primary">{t("auth.email")}</label>
            <input
              id="register-email"
              name="register-email"
              type="email"
              autoComplete="email"
              required
              placeholder={t("auth.email")}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input px-4 py-3 text-sm"
            />
          </div>

          <div>
            <label htmlFor="register-dob" className="mb-2 block text-sm font-semibold text-primary">Date of Birth</label>
            <input
              id="register-dob"
              name="register-dob"
              type="date"
              autoComplete="bday"
              required
              min="1900-01-01"
              max={maxDate}
              value={dob}
              onChange={(e) => setDob(e.target.value)}
              className="input px-4 py-3 text-sm uppercase"
            />
          </div>

          <div>
            <label htmlFor="register-password" className="mb-2 block text-sm font-semibold text-primary">{t("auth.password")}</label>
            <div className="relative">
              <input
                id="register-password"
                name="register-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                placeholder={t("auth.password")}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input py-3 pl-4 pr-12 text-sm"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute inset-y-0 right-0 flex items-center pr-1"
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                <span className="rounded-lg p-2.5 text-neutral transition-colors hover:bg-surface-inactive hover:text-primary">
                  {showPassword ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                </span>
              </button>
            </div>
          </div>

          <div>
            <label htmlFor="register-confirmPassword" className="mb-2 block text-sm font-semibold text-primary">{t("auth.confirmPassword")}</label>
            <div className="relative">
              <input
                id="register-confirmPassword"
                name="register-confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                placeholder={t("auth.confirmPassword")}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="input py-3 pl-4 pr-12 text-sm"
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute inset-y-0 right-0 flex items-center pr-1"
                aria-label={showConfirmPassword ? "Hide password" : "Show password"}
              >
                <span className="rounded-lg p-2.5 text-neutral transition-colors hover:bg-surface-inactive hover:text-primary">
                  {showConfirmPassword ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                </span>
              </button>
            </div>
          </div>

          <div className="pt-1">
            <button
              type="submit"
              disabled={isLoading}
              className="btn-primary w-full px-4 py-3 text-sm"
            >
              {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              {isLoading ? t("auth.createAccount") + '...' : t("auth.createAccount")}
            </button>
          </div>
        </form>
      </div>
    </PageLayout>
  );
};

export default Signup;
