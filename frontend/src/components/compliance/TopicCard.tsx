import React, { useState } from 'react';
import { ComplianceFinding } from '../../types';
import { ChevronDown, ChevronUp, AlertTriangle, CheckCircle, Info, FileWarning } from 'lucide-react';

interface TopicCardProps {
  finding: ComplianceFinding;
}

const TopicCard: React.FC<TopicCardProps> = ({ finding }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const getStatusBadgeColors = (status: string) => {
    switch (status) {
      case 'COMPLIANT': return 'bg-[#F0FDF4] text-[#166534] border-[#bbf7d0] dark:bg-[#052E16] dark:text-[#4ADE80] dark:border-[#166534]';
      case 'POTENTIALLY_NON_COMPLIANT': return 'bg-[#FEF2F2] text-[#B91C1C] border-[#FCA5A5] dark:bg-[#450A0A] dark:text-[#F87171] dark:border-[#7F1D1D]';
      case 'POTENTIALLY_MISSING': return 'bg-[#FFFBEB] text-[#92400E] border-[#FDE68A] dark:bg-[#451A03] dark:text-[#FBBF24] dark:border-[#78350F]';
      default: return 'bg-surface-inactive text-primary border-border';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'COMPLIANT': return <CheckCircle className="w-5 h-5 text-[#166534] dark:text-[#4ADE80] max-sm:shrink-0" />;
      case 'POTENTIALLY_NON_COMPLIANT': return <AlertTriangle className="w-5 h-5 text-[#B91C1C] dark:text-[#F87171] max-sm:shrink-0" />;
      case 'POTENTIALLY_MISSING': return <FileWarning className="w-5 h-5 text-[#B45309] dark:text-[#FBBF24] max-sm:shrink-0" />;
      default: return <Info className="w-5 h-5 text-neutral max-sm:shrink-0" />;
    }
  };

  const formatTitle = (topic: string) => {
    return topic.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  return (
    <div className="border border-border rounded-sm bg-surface overflow-hidden shadow-sm hover:shadow-md transition-shadow">
      {/* Header */}
      <div 
        className="px-4 py-3.5 flex items-center justify-between cursor-pointer hover:bg-canvas transition-colors max-sm:gap-2"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-3 max-sm:flex-1 max-sm:min-w-0">
          {getStatusIcon(finding.status)}
          <span className="font-bold text-primary text-base">{formatTitle(finding.topic)}</span>
        </div>
        <div className="flex items-center gap-3 shrink-0 ml-4 max-sm:ml-1.5 max-sm:gap-2">
          <span className={`px-2.5 py-1 text-xs font-bold rounded-sm border shrink-0 max-sm:shrink max-sm:max-w-[110px] max-sm:text-center max-sm:leading-[1.1] ${getStatusBadgeColors(finding.status)}`}>
            {finding.status.replace(/_/g, ' ')}
          </span>
          {isExpanded ? <ChevronUp className="w-5 h-5 text-neutral shrink-0" /> : <ChevronDown className="w-5 h-5 text-neutral shrink-0" />}
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="px-5 py-5 border-t border-border bg-surface transition-colors flex flex-col gap-6">
          
          {/* Analysis */}
          <div>
            <h4 className="text-xs font-bold text-neutral uppercase tracking-widest mb-2">Analysis</h4>
            <p className="text-sm font-medium text-primary leading-relaxed">{finding.analysis}</p>
          </div>
          
          {/* Evidence and Law */}
          <div className="grid md:grid-cols-2 gap-6">
            <div className="flex flex-col h-full">
              <h4 className="text-xs font-bold text-neutral uppercase tracking-widest mb-2">Contract Evidence</h4>
              <div className="bg-canvas p-4 rounded-sm border border-border-strong text-sm text-primary italic leading-relaxed flex-1 shadow-sm">
                "{finding.contract_evidence}"
              </div>
            </div>
            <div className="flex flex-col h-full">
              <h4 className="text-xs font-bold text-neutral uppercase tracking-widest mb-2">Indian Employment Law Provision</h4>
              <div className="bg-canvas p-4 rounded-sm border border-border-strong text-sm text-primary font-semibold leading-relaxed flex-1 shadow-sm">
                {finding.law_evidence}
              </div>
            </div>
          </div>

          {/* Recommendation */}
          <div>
            <h4 className="text-xs font-bold text-neutral uppercase tracking-widest mb-2">Recommendation</h4>
            <div className="text-sm text-primary font-bold bg-accent-light border border-accent p-4 rounded-sm shadow-sm">
              {finding.recommendation}
            </div>
          </div>

        </div>
      )}
    </div>
  );
};

export default TopicCard;
