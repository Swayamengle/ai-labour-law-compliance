import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../context/SettingsContext';
import { useTranslation } from '../hooks/useTranslation';
import PublicFooter from '../components/public/PublicFooter';
import { 
  Scale, 
  FileSearch, 
  ShieldCheck, 
  ArrowRight, 
  Menu, 
  X, 
  CheckCircle2, 
  AlertTriangle, 
  FileText,
  Briefcase,
  Users,
  Building2,
  Gavel,
  Cpu,
  Database,
  Globe
} from 'lucide-react';

// Scroll reveal hook for ONE-TIME animations
const useInView = (threshold = 0.1) => {
  const ref = useRef<HTMLDivElement>(null);
  const [inView, setInView] = useState(false);

  useEffect(() => {
    const current = ref.current;
    if (!current) return;
    
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setInView(true);
        // Only trigger once
        observer.unobserve(current);
      }
    }, { threshold, rootMargin: '0px 0px -50px 0px' });
    
    observer.observe(current);
    return () => observer.disconnect();
  }, [threshold]);

  return { ref, inView };
};

// Reusable animation wrappers
const FadeUp: React.FC<{ children: React.ReactNode; delay?: number; className?: string }> = ({ children, delay = 0, className = "" }) => {
  const { ref, inView } = useInView();
  return (
    <div 
      ref={ref} 
      className={`transition-all duration-700 ease-out ${inView ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
};

const SlideIn: React.FC<{ children: React.ReactNode; direction?: 'left' | 'right'; delay?: number; className?: string }> = ({ children, direction = 'left', delay = 0, className = "" }) => {
  const { ref, inView } = useInView(0.2);
  const initialTransform = direction === 'left' ? '-translate-x-12' : 'translate-x-12';
  return (
    <div 
      ref={ref} 
      className={`transition-all duration-1000 ease-out ${inView ? 'opacity-100 translate-x-0' : `opacity-0 ${initialTransform}`} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
};

// Interactive Carousel for Capabilities
const ProcessingCarousel = () => {
  const { t } = useTranslation();
  const [activeState, setActiveState] = useState(0);
  const states = [
    { label: t("pipeline.docUploaded"), color: "bg-[#334155]", text: "text-white", icon: FileText, border: "border-[#475569]" },
    { label: t("pipeline.extracting"), color: "bg-accent/20", text: "text-accent", icon: FileSearch, border: "border-accent/50" },
    { label: t("pipeline.retrieving"), color: "bg-[#2563EB]/20", text: "text-[#60A5FA]", icon: Database, border: "border-[#2563EB]/50" },
    { label: t("pipeline.analyzing"), color: "bg-[#8B5CF6]/20", text: "text-[#A78BFA]", icon: Cpu, border: "border-[#8B5CF6]/50" },
    { label: t("pipeline.risk"), color: "bg-[#E11D48]/20", text: "text-[#FB7185]", icon: AlertTriangle, border: "border-[#E11D48]/50" },
    { label: t("pipeline.recommendation"), color: "bg-[#10B981]/20", text: "text-[#34D399]", icon: ShieldCheck, border: "border-[#10B981]/50" }
  ];

  useEffect(() => {
    const int = setInterval(() => {
      setActiveState(s => (s + 1) % states.length);
    }, 2500);
    return () => clearInterval(int);
  }, [states.length]);

  return (
    <div className="bg-[#0B1120] border border-[#334155] rounded-md h-full relative overflow-hidden flex flex-col p-6 shadow-inner">
      <h3 className="text-sm font-bold text-[#94A3B8] uppercase tracking-widest mb-6 shrink-0">{t("pipeline.title")}</h3>
      
      <div className="flex-1 flex flex-col justify-center gap-4 relative z-10">
        {states.map((st, idx) => {
          const isActive = idx === activeState;
          const isPast = idx < activeState;
          const Icon = st.icon;
          
          return (
            <div 
              key={idx} 
              className={`flex items-center gap-4 transition-all duration-500 ${isActive ? 'opacity-100 scale-100' : isPast ? 'opacity-40 scale-95' : 'opacity-20 scale-95'}`}
            >
              <div className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 border transition-colors duration-500 ${isActive ? st.color + ' ' + st.border : 'bg-[#1E293B] border-[#334155]'}`}>
                <Icon className={`w-5 h-5 transition-colors duration-500 ${isActive ? st.text : 'text-[#64748B]'}`} />
              </div>
              <div className={`font-bold text-sm transition-colors duration-500 ${isActive ? 'text-white' : 'text-[#64748B]'}`}>
                {st.label}
              </div>
              {isActive && (
                <div className="w-1.5 h-1.5 rounded-full bg-current ml-auto animate-pulse" style={{ color: isActive ? 'inherit' : 'transparent' }}></div>
              )}
            </div>
          );
        })}
      </div>
      
      {/* Background dynamic glow based on active state */}
      <div className="absolute top-1/2 right-0 w-64 h-64 blur-[80px] rounded-full transition-colors duration-1000 opacity-20 pointer-events-none" 
           style={{ backgroundColor: activeState === 4 ? '#E11D48' : activeState === 5 ? '#10B981' : '#14B8A6' }}>
      </div>
    </div>
  );
};

// Animated Workflow Pipeline
const WorkflowPipeline = () => {
  const { t } = useTranslation();
  const { ref, inView } = useInView(0.5);
  const [activeStep, setActiveStep] = useState(-1);
  
  useEffect(() => {
    if (inView && activeStep === -1) {
      // Trigger sequence when fully in view
      setActiveStep(0);
      const int = setInterval(() => {
        setActiveStep(prev => (prev + 1) % 5);
      }, 1500);
      return () => clearInterval(int);
    }
  }, [inView, activeStep]);

  const steps = [
    { num: "01", title: t("step.upload"), desc: t("step.uploadDesc") },
    { num: "02", title: t("step.process"), desc: t("step.processDesc") },
    { num: "03", title: t("step.retrieve"), desc: t("step.retrieveDesc") },
    { num: "04", title: t("step.analyze"), desc: t("step.analyzeDesc") },
    { num: "05", title: t("step.understand"), desc: t("step.understandDesc") }
  ];

  return (
    <div ref={ref} className="relative max-w-5xl mx-auto mt-24">
      {/* Connecting Line (Desktop) */}
      <div className="hidden md:block absolute top-8 left-[10%] right-[10%] h-0.5 bg-[#1E293B] z-0 overflow-hidden rounded-full">
        <div 
          className="h-full bg-accent transition-all duration-[3000ms] ease-out shadow-[0_0_10px_#14B8A6]" 
          style={{ width: inView ? '100%' : '0%' }}
        ></div>
      </div>
      
      <div className="flex flex-col md:flex-row justify-between relative z-10 gap-8 md:gap-0">
        {steps.map((step, i) => {
          const isActive = activeStep === i;
          
          return (
            <div key={i} className="flex flex-col items-center text-center flex-1 transition-all duration-500">
              <div 
                className={`w-16 h-16 rounded-full border-2 flex items-center justify-center font-bold text-xl mb-6 shadow-lg relative transition-all duration-500
                  ${isActive ? 'bg-[#0F766E] border-accent text-white scale-110 shadow-[0_0_20px_rgba(20,184,166,0.3)]' : 'bg-[#1E293B] border-[#334155] text-[#64748B] scale-100'}
                `}
              >
                {step.num}
                {isActive && <div className="absolute inset-0 rounded-full bg-white opacity-20 animate-ping"></div>}
              </div>
              <h3 className={`text-sm font-bold mb-2 tracking-wider transition-colors duration-500 ${isActive ? 'text-white' : 'text-[#64748B]'}`}>
                {step.title}
              </h3>
              <p className={`text-xs font-medium max-w-[140px] leading-relaxed transition-colors duration-500 ${isActive ? 'text-[#94A3B8]' : 'text-[#475569]'}`}>
                {step.desc}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const Home: React.FC = () => {
  const { isAuthenticated, user } = useAuth();
  const { settings, changeLanguage, guestLanguage } = useSettings();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <div className="dark min-h-screen bg-[#0F172A] flex flex-col font-sans text-white selection:bg-accent/30 overflow-x-hidden">
      
      <style>{`
        @keyframes float {
          0%, 100% { transform: translateY(0) rotate(2deg); }
          50% { transform: translateY(-15px) rotate(3deg); }
        }
        @keyframes scan {
          0% { top: 5%; opacity: 0; }
          10% { opacity: 1; }
          90% { opacity: 1; top: 95%; }
          100% { top: 95%; opacity: 0; }
        }
        @keyframes pulse-soft {
          0%, 100% { opacity: 0.5; transform: scale(1); }
          50% { opacity: 1; transform: scale(1.05); }
        }
        .bg-grid-pattern {
          background-size: 40px 40px;
          background-image: linear-gradient(to right, rgba(255, 255, 255, 0.03) 1px, transparent 1px),
                            linear-gradient(to bottom, rgba(255, 255, 255, 0.03) 1px, transparent 1px);
        }
        html { scroll-behavior: smooth; }
      `}</style>

      {/* Navigation - Stable, transitions background on scroll */}
      <header className={`fixed top-0 w-full z-50 transition-all duration-300 ${scrolled ? 'bg-[#0F172A]/95 backdrop-blur-md border-b border-[#1E293B] shadow-lg py-2' : 'bg-[#0F172A] md:bg-transparent py-4 border-b border-transparent'}`}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between">
          <div className="flex items-center gap-2 group cursor-pointer" onClick={() => window.scrollTo({top: 0, behavior: 'smooth'})}>
            <div className="bg-[#F8FAFC] text-[#0F172A] p-1.5 rounded-sm shadow-sm transition-colors group-hover:bg-accent">
              <Scale className="w-5 h-5" />
            </div>
            <span className="font-bold text-xl tracking-tight text-white group-hover:text-accent transition-colors">LexJuris</span>
          </div>
          
          <nav className="hidden md:flex items-center gap-8 text-sm font-bold text-[#94A3B8]">
            {['why', 'how-it-works', 'capabilities', 'users'].map((id) => (
              <a key={id} href={`#${id}`} className="hover:text-white transition-colors relative group">
                {t(`nav.${id.replace(/-([a-z])/g, (g) => g[1].toUpperCase())}`)}
                <span className="absolute -bottom-1.5 left-0 w-0 h-0.5 bg-accent transition-all duration-300 group-hover:w-full"></span>
              </a>
            ))}
            <div className="relative flex items-center gap-1 group">
              <Globe className="w-4 h-4 text-[#94A3B8]" />
              <select
                value={user ? settings?.preferred_language || 'en' : guestLanguage}
                onChange={(e) => changeLanguage(e.target.value)}
                className="bg-transparent text-[#94A3B8] hover:text-white transition-colors cursor-pointer outline-none appearance-none font-bold"
                style={{ WebkitAppearance: 'none', MozAppearance: 'none' }}
              >
                <option value="en" className="bg-[#0F172A]">English</option>
                <option value="hi" className="bg-[#0F172A]">हिन्दी</option>
                <option value="mr" className="bg-[#0F172A]">मराठी</option>
                <option value="gu" className="bg-[#0F172A]">ગુજરાતી</option>
                <option value="bn" className="bg-[#0F172A]">বাংলা</option>
                <option value="ta" className="bg-[#0F172A]">தமிழ்</option>
                <option value="te" className="bg-[#0F172A]">తెలుగు</option>
                <option value="kn" className="bg-[#0F172A]">ಕನ್ನಡ</option>
                <option value="ml" className="bg-[#0F172A]">മലയാളം</option>
                <option value="pa" className="bg-[#0F172A]">ਪੰਜਾਬੀ</option>
              </select>
            </div>
          </nav>

          <div className="hidden md:flex items-center gap-4">
            {isAuthenticated ? (
              <button 
                onClick={() => navigate('/app')}
                className="bg-accent hover:bg-accent-hover text-white px-5 py-2 rounded-sm text-sm font-bold transition-colors shadow-sm"
              >
                {t("nav.goToWorkspace")}
              </button>
            ) : (
              <>
                <Link to="/login" className="text-[#94A3B8] hover:text-white font-bold text-sm transition-colors">{t("nav.signIn")}</Link>
                <Link to="/signup" className="bg-accent hover:bg-accent-hover text-white px-5 py-2 rounded-sm text-sm font-bold transition-colors shadow-[0_4px_14px_0_rgba(20,184,166,0.39)]">
                  {t("nav.register")}
                </Link>
              </>
            )}
          </div>

          <button className="md:hidden text-white" onClick={() => setMobileMenuOpen(!mobileMenuOpen)}>
            {mobileMenuOpen ? <X /> : <Menu />}
          </button>
        </div>

        {/* Mobile menu */}
        <div className={`md:hidden absolute top-full left-0 w-full bg-[#0F172A] border-b border-[#1E293B] shadow-xl transition-all duration-300 origin-top overflow-hidden ${mobileMenuOpen ? 'max-h-[400px] py-4' : 'max-h-0 py-0 border-transparent'}`}>
          <div className="px-4 space-y-4">
            {['why', 'how-it-works', 'capabilities', 'users'].map((id) => (
              <a key={id} href={`#${id}`} className="block text-[#94A3B8] hover:text-white font-bold" onClick={() => setMobileMenuOpen(false)}>
                {t(`nav.${id.replace(/-([a-z])/g, (g) => g[1].toUpperCase())}`)}
              </a>
            ))}
            <div className="pt-4 border-t border-[#1E293B] flex flex-col gap-3">
              <div className="flex items-center justify-between py-2 border-b border-[#1E293B] mb-2">
                <span className="text-white font-bold flex items-center gap-2"><Globe className="w-4 h-4 text-[#94A3B8]" /> {t("nav.language")}</span>
                <select
                  value={user ? settings?.preferred_language || 'en' : guestLanguage}
                  onChange={(e) => changeLanguage(e.target.value)}
                  className="bg-transparent text-accent cursor-pointer outline-none font-bold text-right"
                  style={{ WebkitAppearance: 'none', MozAppearance: 'none' }}
                >
                  <option value="en" className="bg-[#0F172A]">English</option>
                  <option value="hi" className="bg-[#0F172A]">हिन्दी</option>
                  <option value="mr" className="bg-[#0F172A]">मराठी</option>
                  <option value="gu" className="bg-[#0F172A]">ગુજરાતી</option>
                  <option value="bn" className="bg-[#0F172A]">বাংলা</option>
                  <option value="ta" className="bg-[#0F172A]">தமிழ்</option>
                  <option value="te" className="bg-[#0F172A]">తెలుగు</option>
                  <option value="kn" className="bg-[#0F172A]">ಕನ್ನಡ</option>
                  <option value="ml" className="bg-[#0F172A]">മലയാളം</option>
                  <option value="pa" className="bg-[#0F172A]">ਪੰਜਾਬੀ</option>
                </select>
              </div>
              {isAuthenticated ? (
                <button onClick={() => navigate('/app')} className="bg-accent text-white py-2 rounded-sm font-bold w-full">{t("nav.goToWorkspace")}</button>
              ) : (
                <>
                  <Link to="/login" className="text-center text-white font-bold py-2 border border-[#334155] rounded-sm w-full">{t("nav.signIn")}</Link>
                  <Link to="/signup" className="bg-accent text-white text-center py-2 rounded-sm font-bold w-full">{t("nav.register")}</Link>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* HERO SECTION - Initial subtle text fade + Continuous Document Visual */}
        <section className="bg-[#0F172A] pt-32 pb-24 lg:pt-40 lg:pb-32 relative overflow-hidden">
          <div className="absolute inset-0 bg-grid-pattern opacity-5 pointer-events-none"></div>
          <div className="absolute top-1/4 right-0 w-96 h-96 bg-accent/20 rounded-full blur-[120px] -z-10 pointer-events-none"></div>
          
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-16 items-center relative z-10">
            {/* Subtle load animation for text only */}
            <div className="animate-in fade-in slide-in-from-bottom-4 duration-1000 fill-mode-both @media(prefers-reduced-motion){animate-none}">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#1E293B] border border-[#334155] mb-6">
                <span className="w-2 h-2 rounded-full bg-accent animate-pulse"></span>
                <span className="text-xs font-bold tracking-wide text-[#CBD5E1]">LEGAL AI COMPLIANCE PLATFORM</span>
              </div>
              
              <h1 className="text-4xl md:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.15] mb-6">
                {t("hero.title1")} <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent to-[#2DD4BF]">{t("hero.title2")}</span> {t("hero.title3")}
              </h1>
              <p className="text-lg text-[#94A3B8] mb-10 max-w-xl leading-relaxed font-medium">
                {t("hero.desc")}
              </p>
              
              <div className="flex flex-wrap gap-4">
                {isAuthenticated ? (
                  <button onClick={() => navigate('/app')} className="bg-accent hover:bg-accent-hover text-white px-8 py-3.5 rounded-sm font-bold flex items-center gap-2 transition-colors shadow-[0_0_20px_rgba(20,184,166,0.3)] group">
                    {t("hero.goToWorkspace")} <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </button>
                ) : (
                  <>
                    <button onClick={() => navigate('/signup')} className="bg-accent hover:bg-accent-hover text-white px-8 py-3.5 rounded-sm font-bold flex items-center gap-2 transition-colors shadow-[0_0_20px_rgba(20,184,166,0.3)] group">
                      {t("hero.getStarted")} <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                    </button>
                    <button onClick={() => navigate('/login')} className="bg-[#1E293B] hover:bg-[#334155] border border-[#475569] text-white px-8 py-3.5 rounded-sm font-bold transition-colors">
                      Sign In
                    </button>
                  </>
                )}
              </div>
            </div>
            
            {/* Animated Document Visual - Continuous */}
            <div className="hidden lg:block relative h-[450px]">
              {/* Back Document Layer */}
              <div className="absolute right-12 top-8 w-72 h-[380px] bg-[#1E293B]/60 border border-[#334155] rounded-md shadow-2xl transform rotate-6 scale-95 opacity-50 backdrop-blur-sm"></div>
              
              {/* Main Document */}
              <div className="absolute right-20 top-0 w-[340px] h-[420px] bg-[#1E293B] border border-[#475569] rounded-md shadow-[0_20px_50px_rgba(0,0,0,0.5)] overflow-hidden flex flex-col animate-[float_6s_ease-in-out_infinite] @media(prefers-reduced-motion){animate-none}">
                {/* Document Header */}
                <div className="h-12 bg-[#0F172A] border-b border-[#334155] flex items-center justify-between px-4 shrink-0">
                  <div className="flex items-center gap-2">
                    <FileText className="w-4 h-4 text-[#94A3B8]" />
                    <div className="w-24 h-2 bg-[#334155] rounded-full"></div>
                  </div>
                  <div className="flex items-center gap-1.5 bg-[#0F766E]/20 px-2 py-1 rounded-sm border border-[#0F766E]/50">
                    <div className="w-1.5 h-1.5 rounded-full bg-[#2DD4BF] animate-pulse"></div>
                    <span className="text-[9px] font-bold text-[#2DD4BF] uppercase tracking-wider">Analyzing</span>
                  </div>
                </div>
                
                {/* Document Content */}
                <div className="flex-1 p-6 relative">
                  {/* Scanning Line */}
                  <div className="absolute left-0 w-full h-[2px] bg-[#2DD4BF] shadow-[0_0_15px_4px_rgba(45,212,191,0.4)] z-20 animate-[scan_4s_ease-in-out_infinite] @media(prefers-reduced-motion){hidden}"></div>
                  
                  {/* Text lines */}
                  <div className="space-y-4">
                    <div className="w-3/4 h-3 bg-[#334155] rounded-sm"></div>
                    <div className="w-full h-2 bg-[#334155]/50 rounded-sm"></div>
                    <div className="w-5/6 h-2 bg-[#334155]/50 rounded-sm"></div>
                    
                    {/* Highlighted Clause */}
                    <div className="mt-8 p-3 bg-[#0B1120] border border-[#334155] rounded-sm relative overflow-hidden group">
                      <div className="absolute inset-0 bg-[#0F766E]/10 animate-[pulse-soft_3s_ease-in-out_infinite] @media(prefers-reduced-motion){animate-none}"></div>
                      <div className="flex justify-between items-start mb-3 relative z-10">
                        <div className="w-20 h-2.5 bg-[#64748B] rounded-sm"></div>
                        <span className="px-1.5 py-0.5 text-[8px] font-bold bg-[#7F1D1D]/30 text-[#FCA5A5] border border-[#7F1D1D] rounded-sm">RISK DETECTED</span>
                      </div>
                      <div className="w-full h-2 bg-[#475569] rounded-sm mb-2 relative z-10"></div>
                      <div className="w-4/5 h-2 bg-[#475569] rounded-sm relative z-10"></div>
                    </div>
                    
                    <div className="w-full h-2 bg-[#334155]/50 rounded-sm mt-6"></div>
                    <div className="w-2/3 h-2 bg-[#334155]/50 rounded-sm"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* WHY LEGAL AI - Fade + Subtle Slide (Once) */}
        <section id="why" className="py-24 bg-[#1E293B] border-y border-[#334155] relative scroll-mt-20">
          <div className="absolute inset-0 opacity-[0.03] bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAiIGhlaWdodD0iMjAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGNpcmNsZSBjeD0iMiIgY3k9IjIiIHI9IjIiIGZpbGw9IiNmZmYiLz48L3N2Zz4=')] pointer-events-none"></div>
          
          <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
            <FadeUp>
              <div className="flex items-center gap-4 mb-8">
                <div className="h-px bg-[#475569] flex-1"></div>
                <h2 className="text-sm font-bold text-[#94A3B8] uppercase tracking-widest">Why Legal AI?</h2>
                <div className="h-px bg-[#475569] flex-1"></div>
              </div>
              
              <h3 className="text-3xl md:text-4xl font-bold text-center text-white mb-16 leading-tight max-w-4xl mx-auto">
                Employment contracts can be difficult to review manually and expose organizations or individuals to hidden legal risks.
              </h3>
            </FadeUp>

            <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
              {[
                { icon: Users, title: "For employees:", desc: "Understand potentially important clauses before signing an agreement." },
                { icon: Briefcase, title: "For HR professionals:", desc: "Perform faster preliminary compliance checks on standardized templates." },
                { icon: Building2, title: "For businesses:", desc: "Identify potential compliance issues earlier in the drafting process." },
                { icon: Gavel, title: "For legal consultants:", desc: "Use AI as an additional analysis layer for initial redlining." }
              ].map((item, i) => (
                <FadeUp key={i} delay={(i + 1) * 150}>
                  <div className="bg-[#0F172A] border border-[#334155] p-6 rounded-md h-full flex flex-col group hover:border-accent/50 hover:shadow-lg transition-all duration-300">
                    <item.icon className="w-8 h-8 text-[#64748B] mb-4 group-hover:text-accent transition-colors duration-300" />
                    <h4 className="text-lg font-bold text-white mb-2">{item.title}</h4>
                    <p className="text-[#94A3B8] text-sm font-medium leading-relaxed">{item.desc}</p>
                  </div>
                </FadeUp>
              ))}
            </div>

            <FadeUp delay={800}>
              <div className="bg-[#0B1120] border-l-4 border-accent p-6 rounded-r-md shadow-sm inline-block">
                <p className="text-lg font-bold text-white italic">
                  "From document → legal context → risk → explanation."
                </p>
              </div>
            </FadeUp>
          </div>
        </section>

        {/* HOW IT WORKS - Workflow Progression Animation (NO FADE) */}
        <section id="how-it-works" className="py-24 bg-[#0F172A] overflow-hidden scroll-mt-20">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center">
              <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">How It Works</h2>
              <p className="text-[#94A3B8] font-medium max-w-2xl mx-auto">A seamless pipeline from unstructured document to explainable legal insight.</p>
            </div>
            
            <WorkflowPipeline />
          </div>
        </section>

        {/* CAPABILITIES - Mixed Stagger & Carousel */}
        <section id="capabilities" className="py-24 bg-[#1E293B] border-t border-[#334155] scroll-mt-20 overflow-hidden">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-16 text-center">Core Capabilities</h2>
            
            <div className="space-y-6">
              {/* Top Row: 1 Large, 1 Rotating Visual */}
              <div className="grid md:grid-cols-5 gap-6">
                <div className="md:col-span-3">
                  {/* Immediate reveal, hover interactive */}
                  <div className="bg-[#0F172A] border border-[#334155] hover:border-[#475569] transition-all hover:-translate-y-1 hover:shadow-xl p-8 rounded-md h-full flex flex-col justify-center relative overflow-hidden group">
                    <div className="absolute right-0 bottom-0 opacity-5 group-hover:opacity-10 group-hover:scale-110 transition-all duration-700">
                      <FileSearch className="w-64 h-64 -mr-16 -mb-16 text-white" />
                    </div>
                    <h3 className="text-2xl font-bold text-white mb-4 relative z-10">CONTRACT INTELLIGENCE</h3>
                    <p className="text-[#94A3B8] font-medium leading-relaxed max-w-md mb-8 relative z-10">
                      Upload employment documents and automatically extract relevant clauses, compensation details, and restrictive covenants.
                    </p>
                    <div className="flex gap-4 relative z-10">
                      <span className="text-xs font-bold bg-[#1E293B] text-[#CBD5E1] px-3 py-1 rounded-full border border-[#475569]">PDF Processing</span>
                      <span className="text-xs font-bold bg-[#1E293B] text-[#CBD5E1] px-3 py-1 rounded-full border border-[#475569]">Clause Extraction</span>
                    </div>
                  </div>
                </div>
                
                <div className="md:col-span-2 h-[300px] md:h-auto">
                  <ProcessingCarousel />
                </div>
              </div>

              {/* Bottom Row: 2 Medium */}
              <div className="grid md:grid-cols-2 gap-6">
                <SlideIn direction="left" delay={200}>
                  <div className="bg-[#0F172A] border border-[#334155] hover:border-accent/50 hover:shadow-lg transition-all duration-300 p-8 rounded-md h-full relative overflow-hidden group">
                    <div className="w-12 h-12 bg-[#1E293B] rounded-sm flex items-center justify-center mb-6 border border-[#475569] group-hover:bg-accent/10 transition-colors">
                      <AlertTriangle className="w-6 h-6 text-accent group-hover:scale-110 transition-transform" />
                    </div>
                    <h3 className="text-lg font-bold text-white mb-3">RISK IDENTIFICATION</h3>
                    <p className="text-[#94A3B8] font-medium text-sm leading-relaxed">
                      Highlight potential compliance concerns, missing statutory requirements, and ambiguous language found during the analysis.
                    </p>
                  </div>
                </SlideIn>
                
                <SlideIn direction="right" delay={200}>
                  <div className="bg-[#0F172A] border border-[#334155] hover:border-accent/50 hover:shadow-lg transition-all duration-300 p-8 rounded-md h-full relative overflow-hidden group">
                    <div className="w-12 h-12 bg-[#1E293B] rounded-sm flex items-center justify-center mb-6 border border-[#475569] group-hover:bg-accent/10 transition-colors">
                      <CheckCircle2 className="w-6 h-6 text-accent group-hover:scale-110 transition-transform" />
                    </div>
                    <h3 className="text-lg font-bold text-white mb-3">EXPLAINABLE RESULTS</h3>
                    <p className="text-[#94A3B8] font-medium text-sm leading-relaxed">
                      See exactly why an issue was identified alongside the corresponding contract evidence and actionable recommendations.
                    </p>
                  </div>
                </SlideIn>
              </div>
            </div>
          </div>
        </section>

        {/* TARGET USERS - Alternating Subtle Slide (Once) */}
        <section id="users" className="py-24 bg-[#0F172A] border-t border-[#1E293B] scroll-mt-20 overflow-hidden">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-20 text-center">Who is it for?</h2>
            
            <div className="space-y-12 relative">
              <div className="hidden md:block absolute left-1/2 top-0 bottom-0 w-px bg-[#1E293B] -translate-x-1/2"></div>
              
              {[
                { title: "Employees", desc: "Understand important clauses and potential implications before signing an employment contract." },
                { title: "HR Managers", desc: "Perform preliminary compliance checks on standardized company employment documentation." },
                { title: "Startups", desc: "Get an accessible, first-level compliance review while scaling operations." },
                { title: "Small Businesses", desc: "Identify potential employment-contract issues before they become formal legal disputes." },
                { title: "Legal Consultants", desc: "Use AI-assisted analysis as a preliminary review tool to speed up manual client audits." }
              ].map((user, i) => {
                const isLeft = i % 2 === 0;
                return (
                  <SlideIn key={i} direction={isLeft ? 'left' : 'right'} delay={i * 100}>
                    <div className={`flex flex-col md:flex-row items-center gap-8 md:gap-16 ${isLeft ? '' : 'md:flex-row-reverse'} group`}>
                      <div className={`w-full md:w-1/2 p-6 rounded-md bg-transparent transition-colors duration-500 group-hover:bg-[#1E293B]/60 ${isLeft ? 'md:text-right' : 'md:text-left'}`}>
                        <h3 className="text-xl font-bold text-white mb-2">{user.title}</h3>
                        <p className="text-[#94A3B8] font-medium leading-relaxed">{user.desc}</p>
                      </div>
                      <div className="hidden md:flex w-4 h-4 rounded-full bg-[#1E293B] border-2 border-[#475569] group-hover:border-accent group-hover:shadow-[0_0_10px_rgba(20,184,166,0.5)] transition-all duration-300 relative z-10 shrink-0"></div>
                      <div className="hidden md:block w-full md:w-1/2"></div>
                    </div>
                  </SlideIn>
                );
              })}
            </div>
          </div>
        </section>

        {/* FINAL CTA - Ambient Glow & Static Text */}
        <section className="py-32 bg-[#0B1120] relative overflow-hidden border-t border-[#1E293B]">
          {/* Ambient Decor - Slow, continuous, non-distracting */}
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-accent/10 rounded-full blur-[100px] pointer-events-none animate-[pulse-soft_6s_ease-in-out_infinite] @media(prefers-reduced-motion){animate-none}"></div>
          <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAiIGhlaWdodD0iNDAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGNpcmNsZSBjeD0iMSIgY3k9IjEiIHI9IjEiIGZpbGw9IiNmZmYiLz48L3N2Zz4=')] opacity-5 pointer-events-none"></div>
          
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10 text-center">
            {/* Stable Text */}
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">Start analyzing your employment contracts.</h2>
            <p className="text-[#94A3B8] mb-10 text-lg font-medium max-w-2xl mx-auto">Create a secure workspace and experience predictive compliance.</p>
            
            {/* Interactive Button */}
            <button 
              onClick={() => navigate('/signup')}
              className="bg-accent hover:bg-accent-hover text-white px-10 py-4 rounded-sm font-bold transition-all hover:scale-[1.02] hover:shadow-[0_0_40px_rgba(20,184,166,0.4)] inline-flex items-center gap-3 text-lg group"
            >
              Register Now <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>
        </section>
      </main>

      {/* FOOTER - Completely Static */}
      <PublicFooter />
    </div>
  );
};

export default Home;
