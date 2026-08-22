import React, { useState } from 'react';
import { ComplianceFinding } from '../../types';
import TopicCard from './TopicCard';
import { ShieldCheck, Download, Loader2, AlertTriangle } from 'lucide-react';
import { chatApi } from '../../api/chat';
import { useChat } from '../../context/ChatContext';

interface ComplianceDashboardProps {
  findings: ComplianceFinding[];
  messageId: number;
}

const ComplianceDashboard: React.FC<ComplianceDashboardProps> = ({ findings, messageId }) => {
  const { activeChatId } = useChat();
  const [isDownloading, setIsDownloading] = useState(false);

  const handleDownload = async () => {
    if (!activeChatId) return;
    setIsDownloading(true);
    try {
      const response = await chatApi.downloadPdf(activeChatId, messageId);
      // Create blob link to download, ensure MIME type is explicitly set
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `compliance_report_${activeChatId}.pdf`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      // Clean up the URL object after download
      setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch (error) {
      console.error("Failed to download PDF", error);
      alert("Failed to download PDF. Please try again.");
    } finally {
      setIsDownloading(false);
    }
  };

  const compliantCount = findings.filter(f => f.status === 'COMPLIANT').length;
  const nonCompliantCount = findings.filter(f => f.status === 'POTENTIALLY_NON_COMPLIANT').length;
  const totalFindings = findings.length;

  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl shadow-sm overflow-hidden my-6 transition-colors">
      {/* Dashboard Header */}
      <div className="bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-700 p-5 sm:flex sm:items-center sm:justify-between transition-colors">
        <div>
          <h3 className="text-lg font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-accent" />
            Compliance Analysis Report
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Found {nonCompliantCount} potential issues across {totalFindings} evaluated topics.
          </p>
        </div>
        <div className="mt-4 sm:mt-0">
          <button
            onClick={handleDownload}
            disabled={isDownloading}
            className="flex items-center gap-2 bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 px-4 py-2 rounded-md font-medium text-sm transition-colors shadow-sm disabled:opacity-50"
          >
            {isDownloading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            Download PDF Report
          </button>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 border-b border-slate-200 dark:border-slate-700 transition-colors">
        <div className="p-4 text-center border-r border-slate-200 dark:border-slate-700">
          <div className="text-2xl font-bold text-slate-800 dark:text-slate-100">{totalFindings}</div>
          <div className="text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400 font-semibold mt-1">Topics Analyzed</div>
        </div>
        <div className="p-4 text-center border-r border-slate-200 dark:border-slate-700">
          <div className="text-2xl font-bold text-green-600 dark:text-green-500">{compliantCount}</div>
          <div className="text-xs uppercase tracking-wider text-green-700 dark:text-green-400 font-semibold mt-1">Compliant</div>
        </div>
        <div className="p-4 text-center border-r border-slate-200 dark:border-slate-700 bg-red-50/30 dark:bg-red-900/10">
          <div className="text-2xl font-bold text-red-600 dark:text-red-500">{nonCompliantCount}</div>
          <div className="text-xs uppercase tracking-wider text-red-700 dark:text-red-400 font-semibold mt-1">Non-Compliant</div>
        </div>
        <div className="p-4 text-center">
          <div className="text-2xl font-bold text-yellow-600 dark:text-yellow-500">
            {totalFindings - compliantCount - nonCompliantCount}
          </div>
          <div className="text-xs uppercase tracking-wider text-yellow-700 dark:text-yellow-400 font-semibold mt-1">Review Needed</div>
        </div>
      </div>

      {/* Findings List */}
      <div className="p-5 bg-slate-50/50 dark:bg-slate-900/50 transition-colors">
        <div className="space-y-3">
          {findings.map((finding, idx) => (
            <TopicCard key={idx} finding={finding} />
          ))}
        </div>
      </div>
      
      {/* Footer */}
      <div className="bg-slate-50 dark:bg-slate-900 border-t border-slate-200 dark:border-slate-700 p-4 text-xs text-slate-500 dark:text-slate-400 flex items-start gap-2 transition-colors">
         <AlertTriangle className="w-4 h-4 text-yellow-500 flex-shrink-0" />
         <p>This report is generated by AI based on Indian Labour Laws. It identifies potential risks but does not replace formal legal counsel.</p>
      </div>
    </div>
  );
};

export default ComplianceDashboard;
