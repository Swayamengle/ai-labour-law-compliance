import React, { useState } from 'react';
import { ComplianceFinding } from '../../types';
import { ChevronDown, ChevronUp, AlertTriangle, CheckCircle, Info, FileWarning } from 'lucide-react';

interface TopicCardProps {
  finding: ComplianceFinding;
}

const TopicCard: React.FC<TopicCardProps> = ({ finding }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'COMPLIANT': return 'bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-400 border-green-200 dark:border-green-800';
      case 'POTENTIALLY_NON_COMPLIANT': return 'bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-400 border-red-200 dark:border-red-800';
      case 'POTENTIALLY_MISSING': return 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-800 dark:text-yellow-400 border-yellow-200 dark:border-yellow-800';
      default: return 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 border-slate-200 dark:border-slate-700';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'COMPLIANT': return <CheckCircle className="w-4 h-4 text-green-600 dark:text-green-500" />;
      case 'POTENTIALLY_NON_COMPLIANT': return <AlertTriangle className="w-4 h-4 text-red-600 dark:text-red-500" />;
      case 'POTENTIALLY_MISSING': return <FileWarning className="w-4 h-4 text-yellow-600 dark:text-yellow-500" />;
      default: return <Info className="w-4 h-4 text-slate-600 dark:text-slate-400" />;
    }
  };

  const formatTitle = (topic: string) => {
    return topic.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  return (
    <div className="border border-slate-200 dark:border-slate-700 rounded-lg bg-white dark:bg-slate-800 overflow-hidden shadow-sm hover:shadow-md transition-shadow">
      <div 
        className="px-4 py-3 flex items-center justify-between cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-700/50 transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-3">
          {getStatusIcon(finding.status)}
          <span className="font-semibold text-slate-800 dark:text-slate-200">{formatTitle(finding.topic)}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className={`px-2.5 py-1 text-xs font-semibold rounded-full border ${getStatusColor(finding.status)}`}>
            {finding.status.replace(/_/g, ' ')}
          </span>
          {isExpanded ? <ChevronUp className="w-5 h-5 text-slate-400" /> : <ChevronDown className="w-5 h-5 text-slate-400" />}
        </div>
      </div>

      {isExpanded && (
        <div className="px-4 py-4 border-t border-slate-100 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/50 space-y-4 transition-colors">
          <div>
            <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-1">Analysis</h4>
            <p className="text-sm text-slate-700 dark:text-slate-300">{finding.analysis}</p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-1">Contract Evidence</h4>
              <div className="bg-white dark:bg-slate-800 p-3 rounded border border-slate-200 dark:border-slate-700 text-sm text-slate-600 dark:text-slate-300 italic">
                "{finding.contract_evidence}"
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-1">Indian Labour Law Provision</h4>
              <div className="bg-white dark:bg-slate-800 p-3 rounded border border-slate-200 dark:border-slate-700 text-sm text-slate-600 dark:text-slate-300 font-medium">
                {finding.law_evidence}
              </div>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-1">Recommendation</h4>
            <p className="text-sm text-slate-700 dark:text-slate-200 bg-blue-50 dark:bg-blue-900/20 border border-blue-100 dark:border-blue-800/50 p-3 rounded">
              {finding.recommendation}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default TopicCard;
