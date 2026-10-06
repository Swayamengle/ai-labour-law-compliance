import React, { useState } from 'react';
import { Link, useNavigate, Navigate } from 'react-router-dom';
import { Scale, Loader2, Eye, EyeOff, AlertCircle, Home, Check } from 'lucide-react';
import { authApi } from '../api/auth';
import { useAuth } from '../context/AuthContext';
import { useTranslation } from '../hooks/useTranslation';
const PageLayout = ({ children, isTerms = false }: { children: React.ReactNode, isTerms?: boolean }) => {
  const { t } = useTranslation();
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

    <div className={`sm:mx-auto sm:w-full ${isTerms ? 'sm:max-w-3xl' : 'sm:max-w-md'} mt-8 sm:mt-0 relative z-10 animate-in fade-in zoom-in-95 duration-500`}>
      <div className="flex justify-center items-center gap-2 text-white font-bold text-3xl mb-8">
        <div className="bg-[#F8FAFC] text-[#0F172A] p-1.5 rounded-sm"><Scale className="w-6 h-6" /></div>
        <span className="font-bold text-2xl tracking-tight text-white">LexJuris</span>
      </div>
      
      {!isTerms && (
        <>
          <h2 className="text-center text-3xl font-bold tracking-tight text-white mb-2">{t("auth.createAccount")}</h2>
          <p className="mt-2 text-center text-sm font-medium text-[#94A3B8] mb-8">
            Already have an account?{' '}
            <Link to="/login" className="font-bold text-white hover:text-accent transition-colors underline underline-offset-4">
              {t("auth.login")}
            </Link>
          </p>
        </>
      )}
      
      {children}
    </div>
  </div>
);
}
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
        <div className="bg-[#1E293B] py-8 px-6 shadow-2xl sm:rounded-md sm:px-10 border border-[#334155]">
          <h2 className="text-2xl font-bold text-white mb-2">Terms & Conditions</h2>
          <p className="text-[#94A3B8] font-medium mb-6">Before continuing to LexJuris AI, please review and confirm the following.</p>
          
          <div className="space-y-6 max-h-[50vh] overflow-y-auto pr-4 mb-8 text-sm custom-scrollbar">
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
                <h3 className="font-bold text-white mb-1">{term.t}</h3>
                <p className="text-[#94A3B8] leading-relaxed">{term.d}</p>
              </div>
            ))}
          </div>
          
          <div className="pt-6 border-t border-[#334155] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
            <label className="flex items-center gap-3 cursor-pointer group">
              <div className={`w-5 h-5 rounded-sm border flex items-center justify-center transition-colors ${termsAccepted ? 'bg-[#10B981] border-[#10B981]' : 'bg-[#0F172A] border-[#475569] group-hover:border-accent'}`}>
                {termsAccepted && <Check className="w-3.5 h-3.5 text-white" />}
              </div>
              <input 
                type="checkbox" 
                className="hidden" 
                checked={termsAccepted}
                onChange={() => setTermsAccepted(!termsAccepted)}
              />
              <span className="text-sm font-bold text-white select-none group-hover:text-accent transition-colors">I have read and agree to the Terms & Conditions.</span>
            </label>
            
            <button
              onClick={handleTermsContinue}
              disabled={!termsAccepted || isLoading}
              className={`px-8 py-2.5 rounded-sm font-bold text-sm transition-all shadow-sm flex items-center gap-2 shrink-0 ${
                termsAccepted && !isLoading
                  ? 'bg-[#10B981] hover:bg-[#059669] text-white cursor-pointer shadow-[0_0_15px_rgba(16,185,129,0.3)]'
                  : 'bg-[#334155] text-[#94A3B8] cursor-not-allowed border border-[#475569]'
              }`}
            >
              {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
              CONTINUE
            </button>
          </div>
          {error && (
            <div className="mt-4 bg-[#7F1D1D]/30 border border-[#7F1D1D] text-[#FCA5A5] px-4 py-3 rounded-sm text-sm flex items-start gap-2">
              <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </div>
      </PageLayout>
    );
  }

  return (
    <PageLayout>
      <div className="bg-[#1E293B] py-8 px-4 shadow-2xl sm:rounded-md sm:px-10 border border-[#334155]">
        <form className="space-y-5" onSubmit={handleSubmit} noValidate autoComplete="off">
          {error && (
            <div className="bg-[#7F1D1D]/30 border border-[#7F1D1D] text-[#FCA5A5] px-4 py-3 rounded-sm text-sm flex items-start gap-2 animate-in slide-in-from-top-2">
              <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}
          
          <div>
            <label htmlFor="register-fullName" className="block text-sm font-bold text-white">{t("auth.fullName")}</label>
            <div className="mt-1">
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
                className="appearance-none block w-full px-3 py-2.5 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-username" className="block text-sm font-bold text-white">{t("auth.username")}</label>
            <div className="mt-1">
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
                className="appearance-none block w-full px-3 py-2.5 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
              />
            </div>
            <p className="mt-1 text-xs font-medium text-[#94A3B8]">
              3–20 characters • letters, numbers and _ only • no spaces
            </p>
          </div>

          <div>
            <label htmlFor="register-email" className="block text-sm font-bold text-white">{t("auth.email")}</label>
            <div className="mt-1">
              <input
                id="register-email"
                name="register-email"
                type="email"
                autoComplete="email"
                required
                placeholder={t("auth.email")}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="appearance-none block w-full px-3 py-2.5 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-dob" className="block text-sm font-bold text-white">Date of Birth</label>
            <div className="mt-1">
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
                className="appearance-none block w-full px-3 py-2.5 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm uppercase transition-colors"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-password" className="block text-sm font-bold text-white">{t("auth.password")}</label>
            <div className="mt-1 relative">
              <input
                id="register-password"
                name="register-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                placeholder={t("auth.password")}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="appearance-none block w-full px-3 py-2.5 pr-10 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
              />
              <button 
                type="button" 
                onClick={() => setShowPassword(!showPassword)}
                className="absolute inset-y-0 right-0 pr-3 flex items-center text-[#64748B] hover:text-white focus:outline-none"
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div>
            <label htmlFor="register-confirmPassword" className="block text-sm font-bold text-white">{t("auth.confirmPassword")}</label>
            <div className="mt-1 relative">
              <input
                id="register-confirmPassword"
                name="register-confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                autoComplete="new-password"
                required
                placeholder={t("auth.confirmPassword")}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="appearance-none block w-full px-3 py-2.5 pr-10 border border-[#475569] rounded-sm shadow-sm bg-[#0F172A] text-white placeholder-[#64748B] focus:outline-none focus:ring-1 focus:ring-accent focus:border-accent sm:text-sm transition-colors"
              />
              <button 
                type="button" 
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute inset-y-0 right-0 pr-3 flex items-center text-[#64748B] hover:text-white focus:outline-none"
                aria-label={showConfirmPassword ? "Hide password" : "Show password"}
              >
                {showConfirmPassword ? <Eye className="w-4 h-4" /> : <EyeOff className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div>
            <button
              type="submit"
              disabled={isLoading}
              className="w-full flex justify-center items-center gap-2 py-3 px-4 border border-transparent rounded-sm shadow-[0_0_15px_rgba(20,184,166,0.2)] text-sm font-bold text-white bg-accent hover:bg-accent-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-accent focus:ring-offset-[#0F172A] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
              {isLoading ? t("auth.createAccount") + '...' : t("auth.createAccount")}
            </button>
          </div>
        </form>
      </div>
    </PageLayout>
  );
};

export default Signup;
