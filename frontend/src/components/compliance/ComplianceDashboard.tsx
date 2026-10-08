import React, { useState } from 'react';
import { ComplianceFinding } from '../../types';
import TopicCard from './TopicCard';
import { ShieldCheck, Download, Loader2, AlertTriangle } from 'lucide-react';
import { chatApi } from '../../api/chat';
import { useChat } from '../../context/ChatContext';
import { useTranslation } from '../../hooks/useTranslation';

interface ComplianceDashboardProps {
  findings: ComplianceFinding[];
  messageId: number;
}

const ComplianceDashboard: React.FC<ComplianceDashboardProps> = ({ findings, messageId }) => {
  const { activeChatId } = useChat();
  const { t } = useTranslation();
  const [isDownloading, setIsDownloading] = useState(false);

  const handleDownload = async () => {
    if (!activeChatId) return;
    setIsDownloading(true);
    try {
      const response = await chatApi.downloadPdf(activeChatId, messageId);
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `compliance_report_${activeChatId}.pdf`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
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
    <div className="card overflow-hidden my-6 transition-colors animate-fade-up">
      {/* Dashboard Header */}
      <div className="bg-canvas border-b border-border p-5 sm:p-6 sm:flex sm:items-center sm:justify-between gap-4 transition-colors">
        <div className="flex items-start gap-3.5">
          <div className="p-2.5 rounded-xl bg-accent-light border border-accent/20 shrink-0">
            <ShieldCheck className="w-6 h-6 text-accent" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-primary tracking-tight">
              {t("compliance.title")}
            </h3>
            <p className="text-sm text-secondary mt-1 font-medium">
              Found {nonCompliantCount} potential issues across {totalFindings} evaluated topics.
            </p>
          </div>
        </div>
        <div className="mt-4 sm:mt-0 shrink-0">
          <button
            onClick={handleDownload}
            disabled={isDownloading}
            className="btn-secondary px-4 py-2 text-sm disabled:opacity-50"
          >
            {isDownloading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {t("compliance.viewReport")}
          </button>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 divide-x divide-y md:divide-y-0 divide-border border-b border-border transition-colors">
        <div className="p-5 text-center">
          <div className="text-3xl font-extrabold tracking-tight text-primary">{totalFindings}</div>
          <div className="text-[11px] uppercase tracking-wider text-neutral font-bold mt-1.5">Topics Analyzed</div>
        </div>
        <div className="p-5 text-center">
          <div className="text-3xl font-extrabold tracking-tight text-emerald-600 dark:text-emerald-400">{compliantCount}</div>
          <div className="text-[11px] uppercase tracking-wider text-emerald-600 dark:text-emerald-400 font-bold mt-1.5">Compliant</div>
        </div>
        <div className="p-5 text-center bg-red-50/70 dark:bg-red-950/25">
          <div className="text-3xl font-extrabold tracking-tight text-red-600 dark:text-red-400">{nonCompliantCount}</div>
          <div className="text-[11px] uppercase tracking-wider text-red-600 dark:text-red-400 font-bold mt-1.5">Non-Compliant</div>
        </div>
        <div className="p-5 text-center">
          <div className="text-3xl font-extrabold tracking-tight text-amber-600 dark:text-amber-400">
            {totalFindings - compliantCount - nonCompliantCount}
          </div>
          <div className="text-[11px] uppercase tracking-wider text-amber-600 dark:text-amber-400 font-bold mt-1.5">Review Needed</div>
        </div>
      </div>

      {/* Findings List */}
      <div className="p-5 sm:p-6 bg-canvas transition-colors">
        <div className="space-y-4">
          {findings.map((finding, idx) => (
            <TopicCard key={idx} finding={finding} />
          ))}
        </div>
      </div>
      
      {/* Footer */}
      <div className="bg-amber-50/60 dark:bg-amber-950/20 border-t border-border p-4 text-xs text-secondary font-medium flex items-start gap-2.5 transition-colors">
         <AlertTriangle className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
         <p>This report is generated by AI based on Indian employment and workplace laws. It identifies potential risks but does not replace formal legal counsel.</p>
      </div>
    </div>
  );
};

export default ComplianceDashboard;
