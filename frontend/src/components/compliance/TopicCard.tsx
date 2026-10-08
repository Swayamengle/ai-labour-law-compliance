import React, { useState } from 'react';
import { ComplianceFinding } from '../../types';
import { ChevronDown, ChevronUp, AlertTriangle, CheckCircle2, Info, FileWarning } from 'lucide-react';

interface TopicCardProps {
  finding: ComplianceFinding;
}

interface SeverityStyle {
  pill: string;
  icon: string;
  tile: string;
}

const getSeverityStyle = (status: string): SeverityStyle => {
  switch (status) {
    case 'COMPLIANT':
      return {
        pill: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800',
        icon: 'text-emerald-600 dark:text-emerald-400',
        tile: 'bg-emerald-50 dark:bg-emerald-950/40',
      };
    case 'POTENTIALLY_NON_COMPLIANT':
      return {
        pill: 'bg-red-50 text-red-700 border-red-200 dark:bg-red-950/50 dark:text-red-300 dark:border-red-800',
        icon: 'text-red-600 dark:text-red-400',
        tile: 'bg-red-50 dark:bg-red-950/40',
      };
    case 'POTENTIALLY_MISSING':
      return {
        pill: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800',
        icon: 'text-amber-600 dark:text-amber-400',
        tile: 'bg-amber-50 dark:bg-amber-950/40',
      };
    default:
      return {
        pill: 'bg-surface-inactive text-secondary border-border',
        icon: 'text-neutral',
        tile: 'bg-surface-inactive',
      };
  }
};

const getStatusIcon = (status: string, className: string) => {
  switch (status) {
    case 'COMPLIANT': return <CheckCircle2 className={`w-5 h-5 max-sm:shrink-0 ${className}`} />;
    case 'POTENTIALLY_NON_COMPLIANT': return <AlertTriangle className={`w-5 h-5 max-sm:shrink-0 ${className}`} />;
    case 'POTENTIALLY_MISSING': return <FileWarning className={`w-5 h-5 max-sm:shrink-0 ${className}`} />;
    default: return <Info className={`w-5 h-5 max-sm:shrink-0 ${className}`} />;
  }
};

const TopicCard: React.FC<TopicCardProps> = ({ finding }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const severity = getSeverityStyle(finding.status);

  const formatTitle = (topic: string) => {
    return topic.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  return (
    <div className="border border-border rounded-2xl bg-surface overflow-hidden shadow-soft hover:shadow-[var(--shadow-lift)] transition-all duration-300">
      {/* Header */}
      <div 
        className="px-4 sm:px-5 py-4 flex items-center justify-between cursor-pointer hover:bg-canvas transition-colors max-sm:gap-2"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-3.5 max-sm:flex-1 max-sm:min-w-0">
          <div className={`p-2 rounded-xl ${severity.tile} shrink-0`}>
            {getStatusIcon(finding.status, severity.icon)}
          </div>
          <span className="font-bold text-primary text-[15px] tracking-tight">{formatTitle(finding.topic)}</span>
        </div>
        <div className="flex items-center gap-2.5 shrink-0 ml-4 max-sm:ml-1.5">
          <span className={`px-3 py-1 text-[11px] font-bold rounded-full border uppercase tracking-wide max-sm:max-w-[110px] max-sm:text-center max-sm:leading-[1.2] ${severity.pill}`}>
            {finding.status.replace(/_/g, ' ')}
          </span>
          {isExpanded ? <ChevronUp className="w-5 h-5 text-neutral shrink-0" /> : <ChevronDown className="w-5 h-5 text-neutral shrink-0" />}
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="px-5 sm:px-6 py-6 border-t border-border bg-canvas transition-colors flex flex-col gap-6 animate-fade-up">
          
          {/* Analysis */}
          <div>
            <h4 className="eyebrow text-neutral mb-2.5">Analysis</h4>
            <p className="text-sm font-medium text-primary leading-relaxed">{finding.analysis}</p>
          </div>
          
          {/* Evidence and Law */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="flex flex-col h-full">
              <h4 className="eyebrow text-neutral mb-2.5">Contract Evidence</h4>
              <div className="bg-surface p-4 rounded-xl border border-border text-sm text-primary italic leading-relaxed flex-1 shadow-soft">
                &ldquo;{finding.contract_evidence}&rdquo;
              </div>
            </div>
            <div className="flex flex-col h-full">
              <h4 className="eyebrow text-neutral mb-2.5">Indian Employment Law Provision</h4>
              <div className="bg-surface p-4 rounded-xl border border-border text-sm text-primary font-semibold leading-relaxed flex-1 shadow-soft">
                {finding.law_evidence}
              </div>
            </div>
          </div>

          {/* Recommendation */}
          <div>
            <h4 className="eyebrow text-neutral mb-2.5">Recommendation</h4>
            <div className="text-sm text-primary font-semibold bg-accent-light border border-accent/30 p-4 rounded-xl shadow-soft leading-relaxed">
              {finding.recommendation}
            </div>
          </div>

        </div>
      )}
    </div>
  );
};

export default TopicCard;
