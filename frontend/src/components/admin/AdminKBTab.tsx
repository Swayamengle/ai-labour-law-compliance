import React, { useEffect, useState, useRef } from 'react';
import {
  BookOpen,
  Upload,
  Trash2,
  Loader2,
  FileText,
  CheckCircle2,
  AlertCircle,
  Clock,
  RefreshCw,
  X,
  ExternalLink,
  ShieldCheck,
  Search,
  Layers,
  Info,
  Globe,
  Check,
  Ban,
  Plus,
  Edit2,
  Eye,
  Download,
  Building2,
  RotateCw,
  Power,
  Wrench,
  Sparkles,
  UploadCloud,
  FileUp,
  ChevronDown,
  ChevronRight,
} from 'lucide-react';
import {
  adminKbApi,
  LegalSource,
  LegalRepository,
  LegalRepositoryCreate,
  DiscoveryStatus,
  ReconcileResponse,
  CoverageOverview,
  MaintenanceJobLog,
} from '../../api/adminKb';
import { useTranslation } from '../../hooks/useTranslation';

export const AdminKBTab: React.FC = () => {
  const { t } = useTranslation();

  // Navigation view within KB Tab: active_kb (default), automated, coverage, manual_upload
  const [activeSubTab, setActiveSubTab] = useState<'automated' | 'coverage' | 'active_kb' | 'manual_upload'>('active_kb');
  const [showDiagnostics, setShowDiagnostics] = useState(false);

  // Repositories state
  const [repositories, setRepositories] = useState<LegalRepository[]>([]);
  const [isLoadingRepos, setIsLoadingRepos] = useState(true);
  const [verifyingRepoId, setVerifyingRepoId] = useState<number | null>(null);

  // Automated Legal Sources state
  const [sources, setSources] = useState<LegalSource[]>([]);
  const [activeSources, setActiveSources] = useState<LegalSource[]>([]);
  const [isLoadingSources, setIsLoadingSources] = useState(true);
  const [isLoadingActiveIndex, setIsLoadingActiveIndex] = useState(false);
  const [sourcesError, setSourcesError] = useState('');
  const [actionSuccess, setActionSuccess] = useState('');

  // Filters
  const [reviewFilter, setReviewFilter] = useState<string>('ALL');
  const [jurisdictionFilter, setJurisdictionFilter] = useState<string>('ALL');
  const [typeFilter, setTypeFilter] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  // Discovery tracking
  const [discoveryStatus, setDiscoveryStatus] = useState<DiscoveryStatus | null>(null);
  const [isDiscovering, setIsDiscovering] = useState(false);

  // Detail Modal
  const [selectedSourceDetail, setSelectedSourceDetail] = useState<{ source: LegalSource; version_history: any[] } | null>(null);

  // Reject Modal
  const [rejectModalSource, setRejectModalSource] = useState<LegalSource | null>(null);
  const [rejectReason, setRejectReason] = useState('');

  // Add / Edit Repository Modal
  const [isRepoModalOpen, setIsRepoModalOpen] = useState(false);
  const [editingRepo, setEditingRepo] = useState<LegalRepository | null>(null);
  const [repoFormData, setRepoFormData] = useState<LegalRepositoryCreate>({
    name: '',
    base_url: '',
    organization: '',
    jurisdiction: 'Central',
    jurisdiction_region: '',
    source_category: 'central_gov',
    description: '',
    is_enabled: true,
  });
  const [repoFormError, setRepoFormError] = useState('');
  const [isSubmittingRepo, setIsSubmittingRepo] = useState(false);

  // Archive Repository Modal
  const [repoToArchive, setRepoToArchive] = useState<LegalRepository | null>(null);
  const [isArchivingRepo, setIsArchivingRepo] = useState(false);

  // Reconciliation state
  const [isReconciling, setIsReconciling] = useState(false);
  const [reconcileResult, setReconcileResult] = useState<ReconcileResponse | null>(null);

  // Action Loading states
  const [processingSourceId, setProcessingSourceId] = useState<number | null>(null);
  const [retryingIndexId, setRetryingIndexId] = useState<number | null>(null);
  const [retryingDownloadId, setRetryingDownloadId] = useState<number | null>(null);
  const [viewingDocId, setViewingDocId] = useState<number | null>(null);
  const [downloadingDocId, setDownloadingDocId] = useState<number | null>(null);

  // Legacy / Manual Upload state
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<{ id: number; title: string } | null>(null);

  // Section 6: Coverage Catalogue state
  const [coverageOverview, setCoverageOverview] = useState<CoverageOverview | null>(null);
  const [isLoadingCoverage, setIsLoadingCoverage] = useState(false);

  // Section 7: Maintenance state
  const [isTriggeringMaintenance, setIsTriggeringMaintenance] = useState(false);
  const [maintenanceHistory, setMaintenanceHistory] = useState<MaintenanceJobLog[]>([]);

  // Section 3: Targeted Recovery state
  const [recoveringSourceId, setRecoveringSourceId] = useState<number | null>(null);

  // Section 5: Manual Upload Modal state
  const [isManualUploadModalOpen, setIsManualUploadModalOpen] = useState(false);
  const [isSubmittingManualUpload, setIsSubmittingManualUpload] = useState(false);
  const [manualUploadError, setManualUploadError] = useState('');
  const [manualUploadForm, setManualUploadForm] = useState({
    file: null as File | null,
    document_title: '',
    authority: '',
    jurisdiction: 'Central',
    jurisdiction_region: '',
    document_type: 'Act',
    source_url: '',
    publication_date: '',
    effective_date: '',
    gazette_notification_number: '',
    upload_reason: '',
  });

  // --- Fetch Functions ---
  const fetchRepositories = async () => {
    setIsLoadingRepos(true);
    try {
      const data = await adminKbApi.getRepositories(false);
      setRepositories(data);
    } catch (err) {
      console.error('Failed to load official repositories list', err);
    } finally {
      setIsLoadingRepos(false);
    }
  };

  const fetchLegalSources = async () => {
    setIsLoadingSources(true);
    setSourcesError('');
    try {
      const data = await adminKbApi.getSources({
        jurisdiction: jurisdictionFilter !== 'ALL' ? jurisdictionFilter : undefined,
        document_type: typeFilter !== 'ALL' ? typeFilter : undefined,
        legal_review_status: reviewFilter !== 'ALL' ? reviewFilter : undefined,
        search: searchQuery.trim() ? searchQuery.trim() : undefined,
      });
      setSources(data);
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to load official legal sources.');
    } finally {
      setIsLoadingSources(false);
    }
  };

  const fetchActiveIndex = async () => {
    setIsLoadingActiveIndex(true);
    try {
      const data = await adminKbApi.getActiveIndex();
      setActiveSources(data);
    } catch (err: any) {
      console.error('Failed to load verified active index', err);
    } finally {
      setIsLoadingActiveIndex(false);
    }
  };

  const fetchCoverageOverview = async () => {
    setIsLoadingCoverage(true);
    try {
      const data = await adminKbApi.getCoverageOverview();
      setCoverageOverview(data);
    } catch (err) {
      console.error('Failed to load coverage overview', err);
    } finally {
      setIsLoadingCoverage(false);
    }
  };

  const fetchMaintenanceHistory = async () => {
    try {
      const logs = await adminKbApi.getMaintenanceHistory();
      setMaintenanceHistory(logs);
    } catch (err) {
      console.error('Failed to load maintenance history', err);
    }
  };

  // Poll discovery progress
  const pollDiscovery = async () => {
    try {
      const status = await adminKbApi.getDiscoveryStatus();
      setDiscoveryStatus(status);
      if (status.is_running) {
        setIsDiscovering(true);
        setTimeout(pollDiscovery, 1200);
      } else {
        setIsDiscovering(false);
        fetchLegalSources();
        fetchActiveIndex();
        fetchRepositories();
        fetchCoverageOverview();
      }
    } catch {
      setTimeout(pollDiscovery, 2500);
    }
  };

  useEffect(() => {
    fetchRepositories();
    fetchLegalSources();
    fetchActiveIndex();
    fetchCoverageOverview();
    fetchMaintenanceHistory();

    adminKbApi.getDiscoveryStatus().then((status) => {
      if (status.is_running) {
        setIsDiscovering(true);
        pollDiscovery();
      }
    }).catch(() => {});
  }, []);

  // --- Handlers: Repositories ---
  const handleOpenAddRepo = () => {
    setEditingRepo(null);
    setRepoFormData({
      name: '',
      base_url: '',
      organization: '',
      jurisdiction: 'Central',
      jurisdiction_region: '',
      source_category: 'central_gov',
      description: '',
      is_enabled: true,
    });
    setRepoFormError('');
    setIsRepoModalOpen(true);
  };

  const handleOpenEditRepo = (repo: LegalRepository) => {
    setEditingRepo(repo);
    setRepoFormData({
      name: repo.name,
      base_url: repo.base_url,
      organization: repo.organization,
      jurisdiction: repo.jurisdiction,
      jurisdiction_region: repo.jurisdiction_region || '',
      source_category: repo.source_category,
      description: repo.description || '',
      is_enabled: repo.is_enabled,
    });
    setRepoFormError('');
    setIsRepoModalOpen(true);
  };

  const handleSaveRepo = async (e: React.FormEvent) => {
    e.preventDefault();
    setRepoFormError('');

    if (!repoFormData.name.trim() || !repoFormData.base_url.trim() || !repoFormData.organization.trim()) {
      setRepoFormError('Please fill in repository name, official URL, and organization.');
      return;
    }

    const urlLower = repoFormData.base_url.trim().toLowerCase();
    if (!urlLower.startsWith('http://') && !urlLower.startsWith('https://')) {
      setRepoFormError('Only valid HTTP and HTTPS website URLs are accepted.');
      return;
    }

    setIsSubmittingRepo(true);
    try {
      if (editingRepo) {
        await adminKbApi.updateRepository(editingRepo.id, repoFormData);
        setActionSuccess(`Updated repository: ${repoFormData.name}`);
      } else {
        await adminKbApi.createRepository(repoFormData);
        setActionSuccess(`Added new official repository: ${repoFormData.name}`);
      }
      setIsRepoModalOpen(false);
      fetchRepositories();
    } catch (err: any) {
      setRepoFormError(err.response?.data?.detail || 'Failed to save official repository.');
    } finally {
      setIsSubmittingRepo(false);
    }
  };

  const handleToggleRepoStatus = async (repo: LegalRepository) => {
    try {
      const updated = await adminKbApi.toggleRepositoryStatus(repo.id, !repo.is_enabled);
      setRepositories(prev => prev.map(r => r.id === repo.id ? updated : r));
      setActionSuccess(`${repo.name} is now ${updated.is_enabled ? 'enabled' : 'disabled'} for discovery.`);
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to change repository status.');
    }
  };

  const handleVerifyRepo = async (repoId: number) => {
    setVerifyingRepoId(repoId);
    try {
      const res = await adminKbApi.verifyRepository(repoId);
      setActionSuccess(res.message || 'Repository URL verified successfully.');
      fetchRepositories();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Verification request failed.');
    } finally {
      setVerifyingRepoId(null);
    }
  };

  const handleArchiveRepo = async () => {
    if (!repoToArchive) return;
    setIsArchivingRepo(true);
    try {
      await adminKbApi.archiveRepository(repoToArchive.id);
      setActionSuccess(`Repository '${repoToArchive.name}' safely archived.`);
      setRepoToArchive(null);
      fetchRepositories();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to archive repository.');
    } finally {
      setIsArchivingRepo(false);
    }
  };

  // --- Handlers: Discovery & Document Actions ---
  const handleTriggerDiscovery = async () => {
    try {
      setIsDiscovering(true);
      setSourcesError('');
      await adminKbApi.startDiscovery();
      setActionSuccess('Automated discovery started across enabled repositories.');
      pollDiscovery();
    } catch (err: any) {
      setIsDiscovering(false);
      setSourcesError(err.response?.data?.detail || 'Failed to trigger discovery.');
    }
  };

  const handleApprove = async (sourceId: number) => {
    setProcessingSourceId(sourceId);
    try {
      const res = await adminKbApi.approveSource(sourceId);
      setActionSuccess(res.message || 'Legal source approved and indexing verified.');
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Approval failed.');
    } finally {
      setProcessingSourceId(null);
    }
  };

  const handleRetryIndexing = async (sourceId: number) => {
    setRetryingIndexId(sourceId);
    try {
      const res = await adminKbApi.retryIndexSource(sourceId);
      setActionSuccess(res.message || 'Document re-indexed successfully.');
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Retry indexing failed.');
    } finally {
      setRetryingIndexId(null);
    }
  };

  const handleRetryDownload = async (sourceId: number) => {
    setRetryingDownloadId(sourceId);
    try {
      const res = await adminKbApi.retryDownloadSource(sourceId);
      setActionSuccess(`Download retry finished: ${res.status || 'OK'}`);
      fetchLegalSources();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Retry download failed.');
    } finally {
      setRetryingDownloadId(null);
    }
  };

  const handleReconcileIndex = async () => {
    setIsReconciling(true);
    try {
      const res = await adminKbApi.reconcileIndex();
      setReconcileResult(res);
      setActionSuccess(`Reconciliation complete. ${res.verified_active} active documents verified in ChromaDB.`);
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Reconciliation failed.');
    } finally {
      setIsReconciling(false);
    }
  };

  const handleViewDocument = async (sourceId: number) => {
    setViewingDocId(sourceId);
    try {
      await adminKbApi.viewDocumentBlob(sourceId);
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Could not view stored document file.');
    } finally {
      setViewingDocId(null);
    }
  };

  const handleDownloadDocument = async (sourceId: number, title: string) => {
    setDownloadingDocId(sourceId);
    try {
      await adminKbApi.downloadDocumentBlob(sourceId, title);
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Could not download stored document file.');
    } finally {
      setDownloadingDocId(null);
    }
  };

  const handleOpenDetail = async (sourceId: number) => {
    try {
      const detail = await adminKbApi.getSourceDetail(sourceId);
      setSelectedSourceDetail(detail);
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to load source details.');
    }
  };

  const handleOpenReject = (source: LegalSource) => {
    setRejectModalSource(source);
    setRejectReason('');
  };

  const handleConfirmReject = async () => {
    if (!rejectModalSource) return;
    setProcessingSourceId(rejectModalSource.id);
    try {
      const res = await adminKbApi.rejectSource(rejectModalSource.id, rejectReason.trim() ? rejectReason.trim() : undefined);
      setActionSuccess(res.message || 'Legal document rejected.');
      setRejectModalSource(null);
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Rejection failed.');
    } finally {
      setProcessingSourceId(null);
    }
  };

  const handleDeleteSource = async () => {
    if (!deleteConfirm) return;
    try {
      await adminKbApi.deleteSource(deleteConfirm.id);
      setActionSuccess(`Deleted '${deleteConfirm.title}'.`);
      setDeleteConfirm(null);
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to delete legal source.');
    }
  };

  // --- Direct Upload Handlers ---
  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setSelectedFiles(Array.from(e.target.files));
    }
  };

  const handleManualUpload = async () => {
    if (selectedFiles.length === 0) return;
    try {
      await adminKbApi.uploadPDFs(selectedFiles);
      await adminKbApi.startIngestion();
      setActionSuccess(`Uploaded ${selectedFiles.length} files. Ingestion running.`);
      setSelectedFiles([]);
      fetchLegalSources();
      fetchActiveIndex();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Failed to upload files.');
    }
  };

  // Section 7: Autonomous Maintenance Handler
  const handleTriggerMaintenance = async () => {
    setIsTriggeringMaintenance(true);
    setSourcesError('');
    try {
      const res = await adminKbApi.triggerMaintenance();
      setActionSuccess(`Maintenance completed: Checked ${res.items_checked}, Recovered ${res.items_recovered}, Failed ${res.items_failed}`);
      fetchRepositories();
      fetchLegalSources();
      fetchActiveIndex();
      fetchCoverageOverview();
      fetchMaintenanceHistory();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Maintenance cycle execution failed.');
    } finally {
      setIsTriggeringMaintenance(false);
    }
  };

  // Section 3: Targeted Alternative Source Recovery Handler
  const handleRecoverSource = async (sourceId: number) => {
    setRecoveringSourceId(sourceId);
    setSourcesError('');
    try {
      const res = await adminKbApi.recoverSource(sourceId);
      setActionSuccess(res.message);
      fetchLegalSources();
      fetchCoverageOverview();
    } catch (err: any) {
      setSourcesError(err.response?.data?.detail || 'Alternative source recovery failed.');
    } finally {
      setRecoveringSourceId(null);
    }
  };

  // Section 5: Manual Upload Modal Handlers
  const handleOpenManualUpload = (preset?: { title?: string; jurisdiction?: string; authority?: string }) => {
    setManualUploadForm({
      file: null,
      document_title: preset?.title || '',
      authority: preset?.authority || '',
      jurisdiction: preset?.jurisdiction || 'Central',
      jurisdiction_region: '',
      document_type: 'Act',
      source_url: '',
      publication_date: '',
      effective_date: '',
      gazette_notification_number: '',
      upload_reason: preset?.title ? `Manual upload fallback for ${preset.title}` : '',
    });
    setManualUploadError('');
    setIsManualUploadModalOpen(true);
  };

  const handleSubmitManualUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    setManualUploadError('');
    if (!manualUploadForm.file) {
      setManualUploadError('Please select a valid PDF file.');
      return;
    }
    if (!manualUploadForm.document_title.trim()) {
      setManualUploadError('Please specify the official document title.');
      return;
    }
    setIsSubmittingManualUpload(true);
    try {
      const created = await adminKbApi.uploadManualLegalDocument({
        file: manualUploadForm.file,
        document_title: manualUploadForm.document_title.trim(),
        authority: manualUploadForm.authority.trim() || undefined,
        jurisdiction: manualUploadForm.jurisdiction,
        jurisdiction_region: manualUploadForm.jurisdiction_region.trim() || undefined,
        document_type: manualUploadForm.document_type,
        source_url: manualUploadForm.source_url.trim() || undefined,
        publication_date: manualUploadForm.publication_date.trim() || undefined,
        effective_date: manualUploadForm.effective_date.trim() || undefined,
        gazette_notification_number: manualUploadForm.gazette_notification_number.trim() || undefined,
        upload_reason: manualUploadForm.upload_reason.trim() || undefined,
      });
      setActionSuccess(`Document uploaded: '${created.document_title}' safely placed in Pending Legal Review.`);
      setIsManualUploadModalOpen(false);
      fetchLegalSources();
      fetchCoverageOverview();
    } catch (err: any) {
      setManualUploadError(err.response?.data?.detail || 'Failed to upload legal document.');
    } finally {
      setIsSubmittingManualUpload(false);
    }
  };

  // Helper badge renderers (presentation-only mappings; backend enums remain unchanged)
  const getReviewBadge = (status: string, indexingStatus?: string, source?: LegalSource) => {
    const failCat = source?.failure_category || '';
    const verStatus = source?.source_verification_status || '';
    const procStatus = source?.processing_status || '';

    if (failCat === 'AUTOMATIC_RETRIEVAL_DISABLED' || verStatus === 'UNVERIFIED_SEED') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
          <Clock className="w-3 h-3" />
          Manual Verification
        </span>
      );
    }
    if (verStatus === 'IDENTITY_MISMATCH' || failCat === 'IDENTITY_MISMATCH' || verStatus === 'METADATA_CONFLICT') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
          <AlertCircle className="w-3 h-3" />
          Verification Required
        </span>
      );
    }
    if (procStatus === 'EXTRACTION_FAILED') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
          <AlertCircle className="w-3 h-3" />
          Processing Requires Attention
        </span>
      );
    }
    if (procStatus === 'DOWNLOAD_FAILED') {
      const label =
        failCat === 'TIMEOUT_ERROR'
          ? 'Source Temporarily Unavailable'
          : failCat === 'HTTP_404_NOT_FOUND'
          ? 'Source Requires Verification'
          : 'Source Unavailable';
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
          <Info className="w-3 h-3" />
          {label}
        </span>
      );
    }
    if (status === 'APPROVED') {
      if (indexingStatus === 'INDEX_FAILED') {
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
            <AlertCircle className="w-3 h-3" />
            Indexing Requires Attention
          </span>
        );
      }
      if (indexingStatus !== 'INDEXED') {
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
            <Clock className="w-3 h-3" />
            Approved (Not Indexed)
          </span>
        );
      }
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
          <CheckCircle2 className="w-3 h-3" />
          Active & Indexed
        </span>
      );
    }
    if (status === 'REJECTED') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-surface-inactive text-neutral border border-border">
          <Ban className="w-3 h-3" />
          Rejected
        </span>
      );
    }
    if (source?.document_type === 'Draft') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
          <Info className="w-3 h-3" />
          Draft — Inspection Only
        </span>
      );
    }
    if (source?.jurisdiction && source.jurisdiction.toLowerCase() !== 'central') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
          <Clock className="w-3 h-3" />
          Jurisdiction Review Required
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-400">
        <Clock className="w-3 h-3" />
        Pending Legal Review
      </span>
    );
  };

  const getTypeBadgeClass = (docType: string) => {
    switch (docType) {
      case 'Act':
        return 'bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300 border-blue-200 dark:border-blue-800';
      case 'Rules':
        return 'bg-purple-50 text-purple-700 dark:bg-purple-950/40 dark:text-purple-300 border-purple-200 dark:border-purple-800';
      case 'Notification':
        return 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300 border-amber-200 dark:border-amber-800';
      case 'Amendment':
        return 'bg-teal-50 text-teal-700 dark:bg-teal-950/40 dark:text-teal-300 border-teal-200 dark:border-teal-800';
      default:
        return 'bg-surface-inactive text-secondary border-border';
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header & Administration Toolbar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-primary tracking-tight">
            Official Indian Legal Knowledge Base Management
          </h2>
          <p className="text-secondary text-sm font-medium mt-1">
            Automated discovery, official source governance, document authenticity, and ChromaDB vector synchronization.
          </p>
        </div>

        {/* Administration Toolbar */}
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => handleOpenManualUpload()}
            className="btn-secondary px-3.5 py-2 text-sm flex items-center gap-1.5 shadow-soft hover:border-accent"
            title="Upload a missing or offline legal instrument directly"
          >
            <UploadCloud className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            {t('kb.uploadLegalDoc', 'Upload Legal Document')}
          </button>

          <button
            onClick={handleOpenAddRepo}
            className="btn-secondary px-3.5 py-2 text-sm flex items-center gap-1.5 shadow-soft hover:border-accent"
            title="Add a new official government legal source website"
          >
            <Plus className="w-4 h-4 text-accent" />
            {t('kb.addSource', 'Add Official Source')}
          </button>

          <button
            onClick={handleTriggerMaintenance}
            disabled={isTriggeringMaintenance || isDiscovering}
            className="btn-secondary px-3.5 py-2 text-sm flex items-center gap-1.5 shadow-soft hover:border-accent disabled:opacity-50"
            title="Execute autonomous maintenance: retry failed URLs with alternative recovery, reconcile vectors, and sync coverage"
          >
            <Wrench className={`w-4 h-4 text-accent ${isTriggeringMaintenance ? 'animate-spin' : ''}`} />
            {isTriggeringMaintenance ? t('kb.maintenanceRunning', 'Maintenance Running...') : t('kb.systemMaintenance', 'Run System Maintenance')}
          </button>

          <button
            onClick={() => {
              fetchRepositories();
              fetchLegalSources();
              fetchActiveIndex();
              fetchCoverageOverview();
              fetchMaintenanceHistory();
            }}
            disabled={isLoadingSources || isDiscovering}
            className="btn-secondary px-3.5 py-2 text-sm disabled:opacity-50"
            title={t('kb.refresh', 'Refresh Knowledge Base Data')}
          >
            <RefreshCw className={`w-4 h-4 ${isLoadingSources || isLoadingRepos ? 'animate-spin' : ''}`} />
            {t('kb.refresh', 'Refresh')}
          </button>

          <button
            onClick={handleTriggerDiscovery}
            disabled={isDiscovering}
            className="btn-primary px-4 py-2 text-sm disabled:opacity-50 flex items-center gap-2 shadow-soft"
          >
            {isDiscovering ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Scanning Repositories...
              </>
            ) : (
              <>
                <Globe className="w-4 h-4" />
                {t('kb.runDiscovery', 'Run Automated Discovery & Sync')}
              </>
            )}
          </button>
        </div>
      </div>

      {/* Alerts */}
      {sourcesError && (
        <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 px-4 py-3.5 rounded-xl shadow-soft flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <p className="font-medium text-sm flex-1">{sourcesError}</p>
          <button onClick={() => setSourcesError('')} className="p-1 hover:text-red-900">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {actionSuccess && (
        <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 px-4 py-3.5 rounded-xl shadow-soft flex items-start gap-3 justify-between">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="w-5 h-5 flex-shrink-0 mt-0.5 text-emerald-600 dark:text-emerald-400" />
            <p className="font-medium text-sm">{actionSuccess}</p>
          </div>
          <button onClick={() => setActionSuccess('')} className="text-emerald-700 dark:text-emerald-300 p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Official Repositories Management Section */}
      <div className="card p-5 border-border bg-gradient-to-r from-accent-light/30 via-transparent to-accent-light/10">
        <div className="flex items-center justify-between mb-3.5">
          <div className="flex items-center gap-2">
            <div className="p-1 rounded-md bg-accent-light text-accent">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <h3 className="font-bold text-sm text-primary tracking-tight">
              {t('kb.manageSources', 'Approved Official Indian Legal Sources')}
            </h3>
          </div>
          <div className="flex items-center gap-2 text-xs font-semibold text-secondary">
            <span>{repositories.filter(r => r.is_enabled).length} Enabled</span>
            <span>•</span>
            <span>{repositories.length} Total Repositories</span>
          </div>
        </div>

        {isLoadingRepos ? (
          <div className="py-8 text-center text-secondary text-sm flex items-center justify-center gap-2">
            <Loader2 className="w-4 h-4 animate-spin text-accent" />
            Loading official repositories...
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {repositories.map((repo) => (
              <div
                key={repo.id}
                className={`bg-surface p-3.5 rounded-xl border transition-all shadow-soft flex flex-col justify-between ${
                  repo.is_enabled ? 'border-border' : 'border-dashed border-border opacity-70 bg-canvas'
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <span className="font-bold text-xs text-primary truncate" title={repo.name}>
                          {repo.name}
                        </span>
                        {!repo.is_enabled && (
                          <span className="text-[9px] font-bold px-1.5 py-0.2 rounded bg-neutral/20 text-neutral">
                            Disabled
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-neutral line-clamp-1 mt-0.5" title={repo.organization}>
                        {repo.organization}
                      </p>
                    </div>

                    <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded bg-surface-inactive text-secondary shrink-0">
                      {repo.jurisdiction_region || repo.jurisdiction}
                    </span>
                  </div>
                </div>

                <div className="mt-3 pt-2.5 border-t border-border flex flex-col gap-2">
                  <div className="flex items-center justify-between text-[11px]">
                    <a
                      href={repo.base_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent hover:underline flex items-center gap-1 font-semibold truncate max-w-[160px]"
                      title={repo.base_url}
                    >
                      <ExternalLink className="w-3 h-3 shrink-0" />
                      {repo.base_url.replace(/^https?:\/\//, '')}
                    </a>
                    <span className="text-neutral font-medium">{repo.document_count} documents</span>
                  </div>

                  {/* Card Action Controls */}
                  <div className="flex items-center justify-between pt-1 text-xs">
                    <div className="flex items-center gap-1">
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        repo.verification_status === 'VERIFIED'
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                          : repo.verification_status === 'OFFICIAL_DOMAIN'
                          ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                          : 'bg-surface-inactive text-neutral'
                      }`}>
                        {repo.verification_status}
                      </span>
                    </div>

                    <div className="flex items-center gap-1">
                      {/* Verify button */}
                      <button
                        onClick={() => handleVerifyRepo(repo.id)}
                        disabled={verifyingRepoId === repo.id}
                        className="p-1 rounded text-neutral hover:text-accent hover:bg-surface-inactive transition-colors"
                        title={t('kb.verifyUrl', 'Verify website reachability')}
                      >
                        {verifyingRepoId === repo.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin text-accent" />
                        ) : (
                          <RotateCw className="w-3.5 h-3.5" />
                        )}
                      </button>

                      {/* Enable / Disable toggle */}
                      <button
                        onClick={() => handleToggleRepoStatus(repo)}
                        className={`p-1 rounded transition-colors ${
                          repo.is_enabled
                            ? 'text-emerald-600 hover:text-emerald-700 hover:bg-emerald-50 dark:hover:bg-emerald-950/40'
                            : 'text-neutral hover:text-primary hover:bg-surface-inactive'
                        }`}
                        title={repo.is_enabled ? 'Disable for future discovery' : 'Enable for automated discovery'}
                      >
                        <Power className="w-3.5 h-3.5" />
                      </button>

                      {/* Edit button */}
                      <button
                        onClick={() => handleOpenEditRepo(repo)}
                        className="p-1 rounded text-neutral hover:text-primary hover:bg-surface-inactive transition-colors"
                        title={t('kb.editSource', 'Edit repository details')}
                      >
                        <Edit2 className="w-3.5 h-3.5" />
                      </button>

                      {/* Archive / Remove button */}
                      <button
                        onClick={() => setRepoToArchive(repo)}
                        className="p-1 rounded text-neutral hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                        title={t('kb.removeSource', 'Remove repository')}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Discovery Running Progress Card */}
      {isDiscovering && (
        <div className="card p-6 border-accent bg-accent-light/20 relative overflow-hidden">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="text-lg font-bold text-primary flex items-center gap-2.5 tracking-tight">
                <Loader2 className="w-5 h-5 text-accent animate-spin" />
                Scanning Enabled Official Indian Legal Sources...
              </h3>
              <p className="text-sm font-medium text-secondary mt-1">
                Checking enabled central repositories, e-Gazette, and State Labour Departments for enactments, amendments, and notifications.
              </p>
            </div>
            <span className="px-3 py-1 bg-accent text-white text-xs font-bold rounded-full animate-pulse">
              SYNC ACTIVE
            </span>
          </div>

          {discoveryStatus?.statistics && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4">
              <div className="bg-surface p-2.5 rounded-xl border border-border text-center">
                <div className="text-xs text-neutral font-medium">Checked</div>
                <div className="text-base font-bold text-primary">{discoveryStatus.statistics.total_checked ?? 0}</div>
              </div>
              <div className="bg-surface p-2.5 rounded-xl border border-border text-center">
                <div className="text-xs text-neutral font-medium">New Extracted</div>
                <div className="text-base font-bold text-emerald-600">{discoveryStatus.statistics.new ?? 0}</div>
              </div>
              <div className="bg-surface p-2.5 rounded-xl border border-border text-center">
                <div className="text-xs text-neutral font-medium">Updated Versions</div>
                <div className="text-base font-bold text-blue-600">{discoveryStatus.statistics.updated ?? 0}</div>
              </div>
              <div className="bg-surface p-2.5 rounded-xl border border-border text-center">
                <div className="text-xs text-neutral font-medium">Unchanged</div>
                <div className="text-base font-bold text-secondary">{discoveryStatus.statistics.skipped ?? 0}</div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* View Sub-Tabs (Active Vector Index prioritized first) */}
      <div className="flex flex-wrap border-b border-border gap-2">
        <button
          onClick={() => {
            setActiveSubTab('active_kb');
            fetchActiveIndex();
          }}
          className={`pb-3 px-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'active_kb'
              ? 'border-accent text-accent'
              : 'border-transparent text-secondary hover:text-primary'
          }`}
        >
          <Layers className="w-4 h-4" />
          {t('kb.activeVectorIndex', 'Active Vector Index')} ({activeSources.length})
        </button>
        <button
          onClick={() => setActiveSubTab('automated')}
          className={`pb-3 px-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'automated'
              ? 'border-accent text-accent'
              : 'border-transparent text-secondary hover:text-primary'
          }`}
        >
          <Globe className="w-4 h-4" />
          Discovered Legal Sources ({sources.length})
        </button>
        <button
          onClick={() => {
            setActiveSubTab('coverage');
            fetchCoverageOverview();
          }}
          className={`pb-3 px-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'coverage'
              ? 'border-accent text-accent'
              : 'border-transparent text-secondary hover:text-primary'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          {t('kb.coverageCatalogue', 'Statutory Coverage')} ({coverageOverview ? `${coverageOverview.coverage_percentage.toFixed(0)}%` : '...'})
        </button>
        <button
          onClick={() => setActiveSubTab('manual_upload')}
          className={`pb-3 px-3 text-sm font-bold flex items-center gap-2 border-b-2 transition-all ${
            activeSubTab === 'manual_upload'
              ? 'border-accent text-accent'
              : 'border-transparent text-secondary hover:text-primary'
          }`}
        >
          <Upload className="w-4 h-4" />
          Direct PDF Upload
        </button>
      </div>

      {/* SUB-TAB 1: AUTOMATED LEGAL SOURCES */}
      {activeSubTab === 'automated' && (
        <div className="space-y-6">
          {/* Legal Review Guardrail Notice */}
          <div className="bg-amber-50/70 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/60 rounded-xl p-3.5 flex items-start gap-3">
            <Info className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <p className="text-xs text-amber-900 dark:text-amber-300 font-medium leading-relaxed">
              <strong>Legal Validity Rule:</strong> Published legal documents are never assumed to be operative without verification.
              All newly discovered enactments remain in <span className="font-semibold underline">Pending Review</span> and are not indexed into active RAG retrieval until approved by an administrator.
            </p>
          </div>

          {/* Filters Bar */}
          <div className="card p-4 transition-colors flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-3 flex-1 min-w-[280px]">
              {/* Search */}
              <div className="relative flex-1 min-w-[180px]">
                <Search className="w-4 h-4 text-neutral absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search acts, codes, notifications..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchLegalSources()}
                  className="w-full bg-canvas border border-border rounded-xl pl-9 pr-3 py-1.5 text-xs font-medium text-primary focus:outline-none focus:border-accent"
                />
              </div>

              {/* Status Filter */}
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-semibold text-neutral">Review:</span>
                <select
                  value={reviewFilter}
                  onChange={(e) => setReviewFilter(e.target.value)}
                  className="bg-canvas border border-border rounded-xl px-2.5 py-1.5 text-xs font-bold text-primary focus:outline-none focus:border-accent"
                >
                  <option value="ALL">All Statuses</option>
                  <option value="PENDING_REVIEW">Pending Review</option>
                  <option value="APPROVED">Approved</option>
                  <option value="REJECTED">Rejected</option>
                </select>
              </div>

              {/* Jurisdiction Filter */}
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-semibold text-neutral">Jurisdiction:</span>
                <select
                  value={jurisdictionFilter}
                  onChange={(e) => setJurisdictionFilter(e.target.value)}
                  className="bg-canvas border border-border rounded-xl px-2.5 py-1.5 text-xs font-bold text-primary focus:outline-none focus:border-accent"
                >
                  <option value="ALL">All Jurisdictions</option>
                  <option value="Central">Central / Union</option>
                  <option value="Delhi">State - Delhi</option>
                  <option value="Maharashtra">State - Maharashtra</option>
                  <option value="Karnataka">State - Karnataka</option>
                </select>
              </div>

              {/* Type Filter */}
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-semibold text-neutral">Type:</span>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="bg-canvas border border-border rounded-xl px-2.5 py-1.5 text-xs font-bold text-primary focus:outline-none focus:border-accent"
                >
                  <option value="ALL">All Types</option>
                  <option value="Act">Act</option>
                  <option value="Rules">Rules</option>
                  <option value="Notification">Notification</option>
                  <option value="Amendment">Amendment</option>
                  <option value="Draft">Draft</option>
                  <option value="Gazette">Gazette</option>
                  <option value="Consolidated Legislation">Consolidated</option>
                </select>
              </div>
            </div>

            <button
              onClick={fetchLegalSources}
              className="btn-secondary px-3 py-1.5 text-xs font-bold shrink-0"
            >
              Filter
            </button>
          </div>

          {/* Sources Table */}
          <div className="card overflow-hidden transition-colors">
            {isLoadingSources ? (
              <div className="flex flex-col items-center justify-center p-12">
                <Loader2 className="w-8 h-8 animate-spin text-accent mb-4" />
                <p className="text-secondary font-medium text-sm">Loading legal knowledge sources...</p>
              </div>
            ) : sources.length === 0 ? (
              <div className="p-12 text-center">
                <div className="w-12 h-12 rounded-full bg-surface-inactive flex items-center justify-center mx-auto mb-3">
                  <BookOpen className="w-6 h-6 text-neutral" />
                </div>
                <h4 className="font-bold text-primary text-base">No Legal Documents Found</h4>
                <p className="font-medium text-secondary text-sm mt-1 mb-4">
                  Trigger automated discovery to scan enabled sources and populate Indian labour laws.
                </p>
                <button
                  onClick={handleTriggerDiscovery}
                  className="btn-primary px-4 py-2 text-sm mx-auto"
                >
                  Run Discovery Now
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto max-h-[620px]">
                <table className="min-w-full divide-y divide-border">
                  <thead className="bg-canvas sticky top-0 z-10 shadow-sm">
                    <tr>
                      <th scope="col" className="px-5 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Document / Provenance
                      </th>
                      <th scope="col" className="px-4 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Jurisdiction & Type
                      </th>
                      <th scope="col" className="px-4 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Version
                      </th>
                      <th scope="col" className="px-4 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Review & Indexing
                      </th>
                      <th scope="col" className="px-4 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Storage & Chunks
                      </th>
                      <th scope="col" className="px-5 py-3 text-right text-[11px] font-bold text-secondary uppercase tracking-wider">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-surface divide-y divide-border transition-colors">
                    {sources.map((s) => (
                      <tr key={s.id} className="hover:bg-canvas transition-colors">
                        {/* Title & Source Provenance */}
                        <td className="px-5 py-3.5 max-w-sm">
                          <div className="flex items-start gap-2">
                            <FileText className="w-4 h-4 text-neutral shrink-0 mt-0.5" />
                            <div className="min-w-0">
                              <span
                                className="text-xs font-bold text-primary line-clamp-2 cursor-pointer hover:text-accent"
                                onClick={() => handleOpenDetail(s.id)}
                                title={s.document_title}
                              >
                                {s.document_title}
                              </span>

                              {/* Source Provenance Link Handling */}
                              <div className="flex items-center gap-2 mt-1 text-[11px] text-neutral">
                                <span className="font-semibold text-secondary">{s.source_name}</span>

                                {s.source_type === 'BUNDLED' ? (
                                  <span className="inline-flex items-center gap-1 text-[10px] font-bold px-1.5 py-0.2 rounded bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300">
                                    {t('kb.bundledDoc', 'Bundled Document')}
                                  </span>
                                ) : s.source_url && (s.source_url.startsWith('http://') || s.source_url.startsWith('https://')) ? (
                                  <a
                                    href={s.source_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-accent hover:underline flex items-center gap-0.5 font-medium"
                                    title="Open official publication source"
                                  >
                                    <ExternalLink className="w-3 h-3" />
                                    Source
                                  </a>
                                ) : (
                                  <span className="text-[10px] text-neutral italic">
                                    {t('kb.sourceUnavailable', 'Original source unavailable')}
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>
                        </td>

                        {/* Jurisdiction & Type */}
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          <div className="flex flex-col gap-1 items-start">
                            <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-extrabold border ${getTypeBadgeClass(s.document_type)}`}>
                              {s.document_type}
                            </span>
                            <span className="text-[11px] font-medium text-secondary">
                              {s.jurisdiction}
                            </span>
                          </div>
                        </td>

                        {/* Version & Hash */}
                        <td className="px-4 py-3.5 whitespace-nowrap text-center">
                          <div className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-surface-inactive text-primary">
                            v{s.version}
                            {s.previous_version_id && (
                              <span className="ml-1 text-[9px] text-blue-600 font-semibold">(Updated)</span>
                            )}
                          </div>
                          <div className="text-[10px] text-neutral font-mono mt-0.5" title={s.content_hash}>
                            {s.content_hash && !['FAILED', 'INVALID', 'IDENTITY_MISMATCH'].includes(s.content_hash)
                              ? `${s.content_hash.substring(0, 8)}...`
                              : '—'}
                          </div>
                        </td>

                        {/* Review & Indexing Status */}
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          <div>
                            {getReviewBadge(s.legal_review_status, s.indexing_status, s)}
                          </div>
                        </td>

                        {/* Storage & Chunks */}
                        <td className="px-4 py-3.5 whitespace-nowrap text-xs">
                          <div className="font-semibold text-primary">
                            {s.is_active && s.chunk_count > 0 ? (
                              <span className="text-accent">{s.chunk_count} chunks</span>
                            ) : s.indexing_status === 'INDEX_FAILED' ? (
                              <span className="text-amber-700 dark:text-amber-300 font-semibold">Pending Index</span>
                            ) : s.processing_status === 'EXTRACTED' || s.processing_status === 'INDEXED' ? (
                              <span className="text-secondary">Extracted</span>
                            ) : (
                              <span className="text-neutral">—</span>
                            )}
                          </div>
                          <div className="text-[11px] text-neutral">
                            {s.page_count && s.page_count > 0 ? `${s.page_count} pages` : '—'}
                          </div>
                        </td>

                        {/* Actions */}
                        <td className="px-4 py-3.5 text-right min-w-[210px]">
                          <div className="flex flex-wrap items-center justify-end gap-1.5">
                            {/* Inspect Detail */}
                            <button
                              onClick={() => handleOpenDetail(s.id)}
                              className="btn-secondary px-2 py-1 text-xs"
                              title="Inspect document metadata & versions"
                            >
                              <Info className="w-3.5 h-3.5" />
                            </button>

                            {/* View Document if local file exists */}
                            {s.can_view_document && (
                              <button
                                onClick={() => handleViewDocument(s.id)}
                                disabled={viewingDocId === s.id}
                                className="p-1 rounded text-neutral hover:text-accent hover:bg-surface-inactive transition-colors"
                                title={t('kb.viewDoc', 'View stored PDF')}
                              >
                                {viewingDocId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <Eye className="w-3.5 h-3.5" />
                                )}
                              </button>
                            )}

                            {/* Download Document if local file exists */}
                            {s.can_view_document && (
                              <button
                                onClick={() => handleDownloadDocument(s.id, s.document_title)}
                                disabled={downloadingDocId === s.id}
                                className="p-1 rounded text-neutral hover:text-accent hover:bg-surface-inactive transition-colors"
                                title={t('kb.downloadDoc', 'Download stored document')}
                              >
                                {downloadingDocId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <Download className="w-3.5 h-3.5" />
                                )}
                              </button>
                            )}

                            {/* Recover from Alternative Source if failed (not disabled seeds) */}
                            {s.processing_status === 'DOWNLOAD_FAILED' && s.failure_category !== 'AUTOMATIC_RETRIEVAL_DISABLED' && (
                              <button
                                onClick={() => handleRecoverSource(s.id)}
                                disabled={recoveringSourceId === s.id}
                                className="px-2 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm transition-colors"
                                title="Autonomous Alternative Official Source Recovery"
                              >
                                {recoveringSourceId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <Sparkles className="w-3.5 h-3.5" />
                                )}
                                {recoveringSourceId === s.id ? t('kb.recovering', 'Recovering...') : t('kb.recoverAlternative', 'Recover')}
                              </button>
                            )}

                            {/* Manual Upload Fallback shortcut */}
                            {s.processing_status === 'DOWNLOAD_FAILED' && (
                              <button
                                onClick={() => handleOpenManualUpload({ title: s.document_title, jurisdiction: s.jurisdiction, authority: s.source_name })}
                                className="px-2 py-1 bg-surface border border-border hover:border-accent text-primary rounded-lg text-xs font-semibold flex items-center gap-1 shadow-sm transition-colors"
                                title="Upload verified local PDF fallback"
                              >
                                <UploadCloud className="w-3.5 h-3.5 text-accent" />
                                Upload
                              </button>
                            )}

                            {/* Retry Download if download failed (not disabled seeds) */}
                            {s.processing_status === 'DOWNLOAD_FAILED' && s.source_url && s.failure_category !== 'AUTOMATIC_RETRIEVAL_DISABLED' && (
                              <button
                                onClick={() => handleRetryDownload(s.id)}
                                disabled={retryingDownloadId === s.id}
                                className="px-2 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm transition-colors"
                                title="Retry download"
                              >
                                {retryingDownloadId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <RotateCw className="w-3.5 h-3.5" />
                                )}
                                Retry
                              </button>
                            )}

                            {/* Retry Indexing if approved but index failed */}
                            {s.legal_review_status === 'APPROVED' && s.indexing_status === 'INDEX_FAILED' && (
                              <button
                                onClick={() => handleRetryIndexing(s.id)}
                                disabled={retryingIndexId === s.id}
                                className="px-2 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm transition-colors"
                                title={t('kb.retryIndexing', 'Retry ChromaDB vector indexing')}
                              >
                                {retryingIndexId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <RotateCw className="w-3.5 h-3.5" />
                                )}
                                Re-Index
                              </button>
                            )}

                            {/* Approve (only extracted, eligible Central non-Draft non-mismatched documents) */}
                            {s.legal_review_status !== 'APPROVED' &&
                              s.processing_status === 'EXTRACTED' &&
                              s.document_type !== 'Draft' &&
                              s.jurisdiction.toLowerCase() === 'central' &&
                              s.source_verification_status !== 'IDENTITY_MISMATCH' &&
                              s.source_verification_status !== 'METADATA_CONFLICT' && (
                              <button
                                onClick={() => handleApprove(s.id)}
                                disabled={processingSourceId === s.id}
                                className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm transition-colors disabled:opacity-50"
                                title="Approve and index into active legal knowledge base"
                              >
                                {processingSourceId === s.id ? (
                                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                ) : (
                                  <Check className="w-3.5 h-3.5" />
                                )}
                                Approve
                              </button>
                            )}

                            {/* Reject */}
                            {s.legal_review_status !== 'REJECTED' && (
                              <button
                                onClick={() => handleOpenReject(s)}
                                disabled={processingSourceId === s.id}
                                className="px-2.5 py-1 bg-amber-600/90 hover:bg-amber-700 text-white rounded-lg text-xs font-bold flex items-center gap-1 shadow-sm transition-colors disabled:opacity-50"
                                title="Reject or revoke active status"
                              >
                                <Ban className="w-3.5 h-3.5" />
                                Reject
                              </button>
                            )}

                            {/* Delete */}
                            <button
                              onClick={() => setDeleteConfirm({ id: s.id, title: s.document_title })}
                              className="text-neutral hover:text-red-600 p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
                              title="Delete source record"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* SUB-TAB 2: ACTIVE VECTOR INDEX (CHROMA) */}
      {activeSubTab === 'active_kb' && (
        <div className="card overflow-hidden transition-colors">
          <div className="p-4 border-b border-border bg-canvas flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-bold text-primary flex items-center gap-2">
                <Layers className="w-4 h-4 text-accent" />
                Active Knowledge Base Retrieval Index (labour_laws Collection)
              </h3>
              <p className="text-xs text-neutral mt-0.5">
                Only verified, legally approved, and indexed documents are active in ChromaDB.
              </p>
            </div>

            <div className="flex items-center gap-2.5">
              <span className="text-xs font-bold px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                {activeSources.length} Laws Activated
              </span>

              <button
                onClick={handleReconcileIndex}
                disabled={isReconciling}
                className="btn-secondary px-3 py-1.5 text-xs font-bold flex items-center gap-1.5"
                title={t('kb.reconcileIndex', 'Reconcile database records with ChromaDB')}
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isReconciling ? 'animate-spin' : ''}`} />
                {isReconciling ? t('kb.reconciling', 'Reconciling...') : t('kb.reconcileIndex', 'Reconcile Index')}
              </button>
            </div>
          </div>

          {/* Reconciliation Result Banner */}
          {reconcileResult && (
            <div className="p-3.5 bg-accent-light/30 border-b border-border flex items-center justify-between text-xs font-medium">
              <div className="flex items-center gap-2 text-primary">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>
                  Reconciliation: <strong>{reconcileResult.verified_active}</strong> verified active,{' '}
                  <strong>{reconcileResult.reconciled_inconsistencies}</strong> inconsistencies addressed.
                </span>
              </div>
              <button onClick={() => setReconcileResult(null)} className="text-neutral hover:text-primary">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {isLoadingActiveIndex ? (
            <div className="p-12 text-center text-secondary">
              <Loader2 className="w-6 h-6 animate-spin mx-auto text-accent mb-2" />
              Loading verified active index...
            </div>
          ) : activeSources.length === 0 ? (
            <div className="p-12 text-center text-secondary">
              <Layers className="w-8 h-8 mx-auto text-neutral mb-2" />
              <p className="font-bold text-primary">No Active Indexed Laws Found</p>
              <p className="text-xs text-neutral mt-1">Approve discovered sources to populate the active retrieval index.</p>
            </div>
          ) : (
            <div className="overflow-x-auto max-h-[550px]">
              <table className="min-w-full divide-y divide-border">
                <thead className="bg-canvas sticky top-0 z-10 shadow-sm">
                  <tr>
                    <th scope="col" className="px-6 py-3 text-left text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Act / Enactment
                    </th>
                    <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Jurisdiction
                    </th>
                    <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Vectorized Chunks
                    </th>
                    <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Pages
                    </th>
                    <th scope="col" className="px-6 py-3 text-center text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Source Type
                    </th>
                    <th scope="col" className="px-6 py-3 text-right text-[11px] font-bold text-secondary uppercase tracking-wider">
                      Chroma Document ID
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-surface divide-y divide-border">
                  {activeSources.map((s) => (
                    <tr key={s.id} className="hover:bg-canvas transition-colors">
                      <td className="px-6 py-4">
                        <div className="font-bold text-sm text-primary">{s.document_title}</div>
                        <div className="text-xs text-neutral mt-0.5">{s.source_name}</div>
                      </td>
                      <td className="px-6 py-4 text-center">
                        <span className="text-xs font-semibold px-2 py-0.5 rounded bg-surface-inactive text-secondary">
                          {s.jurisdiction}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-center font-bold text-accent">
                        {s.chunk_count} chunks
                      </td>
                      <td className="px-6 py-4 text-center font-medium text-secondary text-sm">
                        {s.page_count}
                      </td>
                      <td className="px-6 py-4 text-center">
                        <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                          s.source_type === 'BUNDLED'
                            ? 'bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300'
                            : 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                        }`}>
                          {s.source_type || 'OFFICIAL'}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-right font-mono text-xs text-neutral">
                        {s.chroma_doc_id || 'Auto'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* SUB-TAB 3: DIRECT MANUAL PDF UPLOAD (PRESERVED) */}
      {activeSubTab === 'manual_upload' && (
        <div>
          <div className="card p-6 mb-8 transition-colors">
            <h3 className="text-lg font-bold text-primary mb-2 tracking-tight">Manual Offline PDF Upload</h3>
            <p className="text-sm text-secondary font-medium mb-6">
              Upload local legal PDF files directly into the repository.
            </p>

            <div className="flex flex-col md:flex-row gap-6">
              <div className="flex-1">
                <input
                  type="file"
                  multiple
                  accept=".pdf"
                  className="hidden"
                  ref={fileInputRef}
                  onChange={handleFileSelect}
                />
                <div
                  onClick={() => fileInputRef.current?.click()}
                  className="border-2 border-dashed border-border-strong hover:border-accent hover:bg-accent-light/40 rounded-2xl p-8 text-center transition-all cursor-pointer"
                >
                  <div className="w-12 h-12 rounded-full bg-accent-light flex items-center justify-center mx-auto mb-3">
                    <Upload className="w-6 h-6 text-accent" />
                  </div>
                  <p className="text-sm font-bold text-primary">Click to select legal PDFs</p>
                  <p className="text-xs font-medium text-secondary mt-1">Files are hashed and processed via PyMuPDF</p>
                </div>
              </div>

              <div className="flex-1 flex flex-col">
                <h4 className="text-sm font-bold text-primary mb-2">Selected Files ({selectedFiles.length})</h4>
                <div className="flex-1 bg-canvas rounded-xl border border-border p-2 overflow-y-auto max-h-48">
                  {selectedFiles.length === 0 ? (
                    <div className="h-full min-h-[80px] flex items-center justify-center text-sm font-medium text-neutral italic">
                      No files selected
                    </div>
                  ) : (
                    <ul className="space-y-2">
                      {selectedFiles.map((file, idx) => (
                        <li key={idx} className="flex items-center justify-between bg-surface p-2.5 rounded-xl border border-border text-xs">
                          <span className="truncate pr-4 font-mono font-medium text-primary">{file.name}</span>
                          <button
                            onClick={() => setSelectedFiles(prev => prev.filter((_, i) => i !== idx))}
                            className="text-neutral hover:text-red-600 p-1 rounded-lg"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                <button
                  onClick={handleManualUpload}
                  disabled={selectedFiles.length === 0}
                  className="btn-primary mt-4 w-full px-4 py-2.5 text-sm"
                >
                  <BookOpen className="w-4 h-4" />
                  Upload & Ingest Selected Files
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 4: LEGAL COVERAGE CATALOGUE */}
      {activeSubTab === 'coverage' && (
        <div className="space-y-6">
          {/* High-level Coverage Overview Card */}
          <div className="card p-6 border-border bg-gradient-to-r from-accent-light/30 via-transparent to-accent-light/10">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-4">
              <div>
                <h3 className="text-lg font-bold text-primary flex items-center gap-2 tracking-tight">
                  <ShieldCheck className="w-5 h-5 text-accent" />
                  {t('kb.coverageCatalogue', 'Indian Labour Law Statutory Coverage Catalogue')}
                </h3>
                <p className="text-xs text-secondary font-medium mt-1">
                  Multi-dimensional compliance mapping across central enactments, labour codes, and state shops & commercial establishments legislation.
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={fetchCoverageOverview}
                  disabled={isLoadingCoverage}
                  className="btn-secondary px-3 py-1.5 text-xs font-bold flex items-center gap-1.5"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${isLoadingCoverage ? 'animate-spin' : ''}`} />
                  Refresh Coverage
                </button>
              </div>
            </div>

            {/* Coverage KPI Metrics & Progress Bar */}
            {coverageOverview && (
              <div className="space-y-4">
                <div>
                  <div className="flex justify-between items-center text-xs font-bold mb-1.5">
                    <span className="text-primary">{t('kb.overallCoverage', 'Overall Compliance Coverage')}</span>
                    <span className="text-accent text-sm font-extrabold">{coverageOverview.coverage_percentage.toFixed(1)}%</span>
                  </div>
                  <div className="w-full h-3 bg-surface-inactive rounded-full overflow-hidden border border-border">
                    <div
                      className={`h-full transition-all duration-500 rounded-full ${
                        coverageOverview.coverage_percentage >= 80
                          ? 'bg-emerald-500'
                          : coverageOverview.coverage_percentage >= 50
                          ? 'bg-accent'
                          : 'bg-amber-500'
                      }`}
                      style={{ width: `${coverageOverview.coverage_percentage}%` }}
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-surface p-3 rounded-xl border border-border text-center">
                    <div className="text-xs text-neutral font-medium">Statutory Mandates</div>
                    <div className="text-lg font-bold text-primary">{coverageOverview.total_requirements}</div>
                  </div>
                  <div className="bg-surface p-3 rounded-xl border border-border text-center">
                    <div className="text-xs text-neutral font-medium">{t('kb.coveredAndActive', 'Verified & Indexed')}</div>
                    <div className="text-lg font-bold text-emerald-600">{coverageOverview.covered_count}</div>
                  </div>
                  <div className="bg-surface p-3 rounded-xl border border-border text-center">
                    <div className="text-xs text-neutral font-medium">In Legal Review</div>
                    <div className="text-lg font-bold text-amber-600">{coverageOverview.pending_review_count}</div>
                  </div>
                  <div className="bg-surface p-3 rounded-xl border border-border text-center">
                    <div className="text-xs text-neutral font-medium">{t('kb.statutoryGap', 'Pending Coverage')}</div>
                    <div className="text-lg font-bold text-secondary">{coverageOverview.missing_gaps_count}</div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Grouped Coverage Domains */}
          {isLoadingCoverage ? (
            <div className="card p-12 text-center text-secondary">
              <Loader2 className="w-6 h-6 animate-spin mx-auto text-accent mb-2" />
              Loading statutory compliance coverage catalogue...
            </div>
          ) : !coverageOverview || Object.keys(coverageOverview.topics).length === 0 ? (
            <div className="card p-12 text-center text-secondary">
              <Info className="w-8 h-8 mx-auto text-neutral mb-2" />
              No coverage requirements loaded. Run migration or sync.
            </div>
          ) : (
            <div className="space-y-6">
              {Object.entries(coverageOverview.topics).map(([topicKey, items]) => {
                const topicTitles: Record<string, string> = {
                  WAGES_REMUNERATION: 'Wages & Remuneration',
                  SOCIAL_SECURITY: 'Social Security & Retirement Benefits',
                  INDUSTRIAL_RELATIONS: 'Industrial Relations & Dispute Resolution',
                  OCCUPATIONAL_SAFETY: 'Occupational Safety, Health & Working Conditions',
                  STATE_SHOPS_ESTABLISHMENTS: 'State Shops & Commercial Establishments',
                };
                const displayTitle = topicTitles[topicKey] || topicKey.replace(/_/g, ' ');
                const coveredInTopic = items.filter(i => i.status === 'APPROVED_INDEXED').length;

                return (
                  <div key={topicKey} className="card overflow-hidden border-border">
                    <div className="p-4 border-b border-border bg-canvas flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-sm text-primary tracking-tight">{displayTitle}</span>
                        <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-surface border border-border text-secondary">
                          {coveredInTopic} / {items.length} Covered
                        </span>
                      </div>
                    </div>

                    <div className="divide-y divide-border">
                      {items.map((req) => (
                        <div key={req.id} className="p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 hover:bg-surface-inactive/30 transition-colors">
                          <div className="space-y-1 flex-1">
                            <div className="flex items-center gap-2">
                              <h4 className="text-sm font-bold text-primary">{req.title}</h4>
                              <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${getTypeBadgeClass(req.instrument_type)}`}>
                                {req.instrument_type}
                              </span>
                              {req.is_mandatory && (
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-surface-inactive text-secondary border border-border font-bold">
                                  Mandatory
                                </span>
                              )}
                            </div>

                            <div className="flex flex-wrap items-center gap-3 text-xs text-secondary font-medium">
                              <span><strong>Jurisdiction:</strong> {req.jurisdiction} {req.region_state ? `(${req.region_state})` : ''}</span>
                              <span>•</span>
                              <span><strong>Issuing Authority:</strong> {req.issuing_authority}</span>
                              {req.statutory_reference && (
                                <>
                                  <span>•</span>
                                  <span className="font-mono text-[11px] text-neutral">{req.statutory_reference}</span>
                                </>
                              )}
                            </div>

                            {req.matched_document_title && (
                              req.status === 'APPROVED_INDEXED' ? (
                                <div className="text-xs text-emerald-700 dark:text-emerald-400 font-semibold flex items-center gap-1.5 mt-0.5">
                                  <CheckCircle2 className="w-3.5 h-3.5" />
                                  Matched Active Source: {req.matched_document_title}
                                </div>
                              ) : (
                                <div className="text-xs text-secondary font-medium flex items-center gap-1.5 mt-0.5">
                                  <Info className="w-3.5 h-3.5 text-neutral" />
                                  {req.status === 'DOWNLOAD_FAILED'
                                    ? `Source Unavailable — ${req.matched_document_title}`
                                    : req.status === 'PENDING_REVIEW'
                                    ? `Candidate Pending Review — ${req.matched_document_title}`
                                    : `Matched Candidate — ${req.matched_document_title}`}
                                </div>
                              )
                            )}
                          </div>

                          {/* Status Badge & Actions */}
                          <div className="flex items-center gap-2 self-end sm:self-center">
                            {req.status === 'APPROVED_INDEXED' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                Active & Indexed
                              </span>
                            ) : req.status === 'INDEX_FAILED' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                                <AlertCircle className="w-3.5 h-3.5" />
                                Indexing Requires Attention
                              </span>
                            ) : req.status === 'APPROVED_NOT_INDEXED' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
                                <Clock className="w-3.5 h-3.5" />
                                Approved (Not Indexed)
                              </span>
                            ) : req.status === 'PENDING_REVIEW' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                                <Clock className="w-3.5 h-3.5" />
                                Pending Legal Review
                              </span>
                            ) : req.status === 'DOWNLOAD_FAILED' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
                                <Info className="w-3.5 h-3.5" />
                                Source Unavailable
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-surface-inactive text-secondary border border-border">
                                <Info className="w-3.5 h-3.5" />
                                Source Requires Verification
                              </span>
                            )}

                            {req.status !== 'APPROVED_INDEXED' && (
                              <div className="flex items-center gap-1.5 ml-2">
                                <button
                                  onClick={() => handleOpenManualUpload({
                                    title: req.title,
                                    jurisdiction: req.jurisdiction,
                                    authority: req.issuing_authority,
                                  })}
                                  className="btn-secondary px-2.5 py-1 text-xs flex items-center gap-1"
                                  title="Upload missing verified document directly"
                                >
                                  <UploadCloud className="w-3.5 h-3.5 text-accent" />
                                  Upload PDF
                                </button>
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* COLLAPSIBLE MAINTENANCE & DIAGNOSTICS SECTION (Collapsed by default) */}
      <div className="card border-border overflow-hidden">
        <button
          type="button"
          onClick={() => setShowDiagnostics((prev) => !prev)}
          className="w-full px-5 py-3.5 bg-surface hover:bg-canvas transition-colors flex items-center justify-between text-left"
        >
          <div className="flex items-center gap-2.5">
            <Wrench className="w-4 h-4 text-secondary" />
            <span className="text-sm font-bold text-primary">Maintenance &amp; Diagnostics</span>
            <span className="text-xs text-neutral font-medium">
              ({sources.filter((s) => s.processing_status === 'DOWNLOAD_FAILED' || s.indexing_status === 'INDEX_FAILED' || s.failure_category).length} diagnostic item(s) • {maintenanceHistory.length} job log(s))
            </span>
          </div>
          {showDiagnostics ? (
            <ChevronDown className="w-4 h-4 text-neutral" />
          ) : (
            <ChevronRight className="w-4 h-4 text-neutral" />
          )}
        </button>

        {showDiagnostics && (
          <div className="p-5 border-t border-border bg-canvas/40 space-y-5">
            {/* Source Technical Diagnostics */}
            <div>
              <h4 className="text-xs font-bold text-secondary uppercase tracking-wider mb-2.5">
                External Source &amp; Indexing Diagnostics
              </h4>
              {sources.filter((s) => s.processing_status === 'DOWNLOAD_FAILED' || s.indexing_status === 'INDEX_FAILED' || s.failure_category || s.error_message).length === 0 ? (
                <p className="text-xs text-neutral italic">No technical source diagnostics recorded.</p>
              ) : (
                <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                  {sources
                    .filter((s) => s.processing_status === 'DOWNLOAD_FAILED' || s.indexing_status === 'INDEX_FAILED' || s.failure_category || s.error_message)
                    .map((s) => (
                      <div key={`diag-${s.id}`} className="bg-surface border border-border rounded-xl p-3 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div className="min-w-0 space-y-1">
                          <div className="font-bold text-primary truncate">{s.document_title}</div>
                          <div className="flex flex-wrap items-center gap-2 text-[11px] text-secondary">
                            <span className="font-mono bg-surface-inactive px-1.5 py-0.5 rounded border border-border">
                              {s.failure_category || s.indexing_status || s.processing_status}
                              {s.http_status ? ` [${s.http_status}]` : ''}
                            </span>
                            {s.download_attempts ? <span>Attempts: {s.download_attempts}</span> : null}
                          </div>
                          {s.error_message && (
                            <div className="text-[11px] font-mono text-secondary break-all">{s.error_message}</div>
                          )}
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <button
                            onClick={() => handleOpenDetail(s.id)}
                            className="btn-secondary px-2.5 py-1 text-xs"
                          >
                            Details
                          </button>
                          <button
                            onClick={() => handleOpenManualUpload({ title: s.document_title, jurisdiction: s.jurisdiction, authority: s.source_name })}
                            className="btn-secondary px-2.5 py-1 text-xs"
                          >
                            Upload PDF
                          </button>
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </div>

            {/* Maintenance Job History */}
            <div>
              <h4 className="text-xs font-bold text-secondary uppercase tracking-wider mb-2.5">
                Maintenance Job History
              </h4>
              {maintenanceHistory.length === 0 ? (
                <p className="text-xs text-neutral italic">No maintenance cycles have been executed yet.</p>
              ) : (
                <div className="space-y-2">
                  {maintenanceHistory.map((job) => (
                    <div key={job.id} className="bg-surface border border-border rounded-xl px-3.5 py-2.5 text-xs flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="font-bold text-primary">{job.job_type}</span>
                        <span className="text-neutral ml-2">by {job.triggered_by}</span>
                      </div>
                      <div className="flex items-center gap-3 text-secondary">
                        <span>Checked: {job.items_checked}</span>
                        <span>Recovered: {job.items_recovered}</span>
                        <span>Unresolved: {job.items_failed}</span>
                        <span className="text-neutral">{new Date(job.started_at).toLocaleString()}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ADD / EDIT REPOSITORY MODAL */}
      {isRepoModalOpen && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-xl overflow-hidden border border-border animate-fade-up max-h-[90vh] flex flex-col">
            <div className="p-5 border-b border-border flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-lg bg-accent-light text-accent">
                  <Building2 className="w-5 h-5" />
                </div>
                <h3 className="text-lg font-bold text-primary tracking-tight">
                  {editingRepo ? t('kb.editSource', 'Edit Official Legal Source') : t('kb.addSource', 'Add Official Legal Source')}
                </h3>
              </div>
              <button
                onClick={() => setIsRepoModalOpen(false)}
                className="text-neutral hover:text-primary p-1 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveRepo} className="p-6 overflow-y-auto space-y-4 text-xs font-medium">
              {repoFormError && (
                <div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{repoFormError}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.repoName', 'Repository Name')} *
                </label>
                <input
                  type="text"
                  placeholder="e.g. Haryana Labour Department"
                  value={repoFormData.name}
                  onChange={(e) => setRepoFormData({ ...repoFormData, name: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.websiteUrl', 'Official Website URL')} *
                </label>
                <input
                  type="url"
                  placeholder="https://hrylabour.gov.in"
                  value={repoFormData.base_url}
                  onChange={(e) => setRepoFormData({ ...repoFormData, base_url: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent font-mono text-xs"
                  required
                />
                <p className="text-[11px] text-neutral mt-1">Must be an official HTTP/HTTPS government website.</p>
              </div>

              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.organization', 'Organization / Department')} *
                </label>
                <input
                  type="text"
                  placeholder="e.g. Department of Labour, Government of Haryana"
                  value={repoFormData.organization}
                  onChange={(e) => setRepoFormData({ ...repoFormData, organization: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.jurisdiction', 'Jurisdiction')} *
                  </label>
                  <select
                    value={repoFormData.jurisdiction}
                    onChange={(e) => setRepoFormData({ ...repoFormData, jurisdiction: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  >
                    <option value="Central">Central / Union</option>
                    <option value="State">State Government</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.region', 'Region / State')}
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Haryana"
                    value={repoFormData.jurisdiction_region || ''}
                    onChange={(e) => setRepoFormData({ ...repoFormData, jurisdiction_region: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.category', 'Source Category')}
                </label>
                <select
                  value={repoFormData.source_category}
                  onChange={(e) => setRepoFormData({ ...repoFormData, source_category: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                >
                  <option value="central_gov">Central Government Ministry</option>
                  <option value="state_gov">State Government Department</option>
                  <option value="gazette">Official Gazette Publication</option>
                  <option value="statutory_repo">Statutory Legal Repository (e.g. India Code)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.description', 'Description')}
                </label>
                <textarea
                  rows={2}
                  placeholder="Official repository publishing employment enactments and notifications..."
                  value={repoFormData.description || ''}
                  onChange={(e) => setRepoFormData({ ...repoFormData, description: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                />
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  type="checkbox"
                  id="repo_enabled"
                  checked={repoFormData.is_enabled}
                  onChange={(e) => setRepoFormData({ ...repoFormData, is_enabled: e.target.checked })}
                  className="w-4 h-4 rounded border-border text-accent focus:ring-accent"
                />
                <label htmlFor="repo_enabled" className="text-xs font-bold text-primary cursor-pointer">
                  {t('kb.enabledDiscovery', 'Enabled for automated discovery and synchronization')}
                </label>
              </div>

              <div className="pt-4 border-t border-border flex justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setIsRepoModalOpen(false)}
                  className="btn-secondary px-4 py-2 text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingRepo}
                  className="btn-primary px-4 py-2 text-xs flex items-center gap-1.5"
                >
                  {isSubmittingRepo && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  {t('kb.saveSource', 'Save Repository')}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ARCHIVE CONFIRMATION MODAL */}
      {repoToArchive && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md overflow-hidden border border-border animate-fade-up">
            <div className="p-6">
              <div className="w-12 h-12 rounded-2xl bg-amber-50 dark:bg-amber-950/40 flex items-center justify-center mb-4 text-amber-600 dark:text-amber-400">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-lg font-bold text-primary mb-2 tracking-tight">
                {t('kb.archiveConfirmTitle', 'Remove Official Source Repository?')}
              </h3>
              <p className="text-secondary font-medium mb-4 text-xs leading-relaxed">
                Removing <strong className="text-primary">{repoToArchive.name}</strong> will exclude it from future automated discovery.
                All previously downloaded documents, chunk vectors, and version history will remain safely preserved.
              </p>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setRepoToArchive(null)}
                  className="btn-secondary flex-1 px-4 py-2 text-xs"
                >
                  Cancel
                </button>
                <button
                  onClick={handleArchiveRepo}
                  disabled={isArchivingRepo}
                  className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-xl transition-colors font-bold text-xs shadow-sm flex items-center justify-center gap-1"
                >
                  {isArchivingRepo && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                  Confirm Archive
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* METADATA INSPECTION MODAL */}
      {selectedSourceDetail && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-2xl overflow-hidden border border-border animate-fade-up max-h-[90vh] flex flex-col">
            <div className="p-6 border-b border-border flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="p-1.5 rounded-lg bg-accent-light text-accent">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-lg font-bold text-primary tracking-tight">
                  {t('kb.metadataHistory', 'Legal Document Metadata & History')}
                </h3>
              </div>
              <button
                onClick={() => setSelectedSourceDetail(null)}
                className="text-neutral hover:text-primary p-1.5 rounded-lg hover:bg-surface-inactive"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-5 text-sm">
              <div>
                <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Official Document Title</h4>
                <p className="font-bold text-base text-primary">{selectedSourceDetail.source.document_title}</p>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Jurisdiction</h4>
                  <p className="font-semibold text-primary">{selectedSourceDetail.source.jurisdiction}</p>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Document Type</h4>
                  <span className={`inline-block px-2 py-0.5 rounded text-[11px] font-bold border ${getTypeBadgeClass(selectedSourceDetail.source.document_type)}`}>
                    {selectedSourceDetail.source.document_type}
                  </span>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Version</h4>
                  <p className="font-semibold text-primary">Version {selectedSourceDetail.source.version}</p>
                </div>
              </div>

              {/* Source Provenance Link Handling */}
              <div>
                <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Official Source Website & Provenance</h4>
                <div className="bg-canvas p-3 rounded-xl border border-border space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-secondary">{selectedSourceDetail.source.source_name}</span>
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                      selectedSourceDetail.source.source_type === 'BUNDLED'
                        ? 'bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300'
                        : 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                    }`}>
                      {selectedSourceDetail.source.source_type || 'OFFICIAL'}
                    </span>
                  </div>

                  {selectedSourceDetail.source.source_url && (selectedSourceDetail.source.source_url.startsWith('http://') || selectedSourceDetail.source.source_url.startsWith('https://')) ? (
                    <a
                      href={selectedSourceDetail.source.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent hover:underline flex items-center gap-1 font-mono text-xs break-all"
                    >
                      <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                      {selectedSourceDetail.source.source_url}
                    </a>
                  ) : (
                    <p className="text-xs text-neutral italic">
                      {selectedSourceDetail.source.source_type === 'BUNDLED'
                        ? 'Pre-installed bundled baseline labour law document.'
                        : t('kb.sourceUnavailable', 'Original source unavailable')}
                    </p>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Publication Date</h4>
                  <p className="font-medium text-secondary">{selectedSourceDetail.source.publication_date || 'Not specified'}</p>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Effective / Enforcement Date</h4>
                  <p className="font-medium text-secondary">{selectedSourceDetail.source.effective_date || 'Pending / Under notification'}</p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Review Status</h4>
                  <p className="font-semibold text-primary">{selectedSourceDetail.source.legal_review_status}</p>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Indexing Status</h4>
                  <p className={`font-semibold ${selectedSourceDetail.source.indexing_status === 'INDEXED' ? 'text-emerald-600' : selectedSourceDetail.source.indexing_status === 'INDEX_FAILED' ? 'text-amber-600' : 'text-neutral'}`}>
                    {selectedSourceDetail.source.indexing_status || (selectedSourceDetail.source.is_active ? 'INDEXED' : 'NOT_INDEXED')}
                  </p>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Local Document</h4>
                  <p className="font-semibold text-primary">
                    {selectedSourceDetail.source.can_view_document ? 'Available (PDF)' : 'Not on disk'}
                  </p>
                </div>
              </div>

              <div>
                <h4 className="text-xs font-bold text-neutral uppercase tracking-wider mb-1">Content Hash (SHA-256)</h4>
                <p className="font-mono text-xs bg-canvas p-2.5 rounded-lg border border-border break-all text-secondary">
                  {selectedSourceDetail.source.content_hash}
                </p>
              </div>

              {/* Section 2: Detailed Failure Diagnostics */}
              {(selectedSourceDetail.source.processing_status === 'DOWNLOAD_FAILED' || selectedSourceDetail.source.failure_category || selectedSourceDetail.source.error_message) && (
                <div className="bg-surface-inactive border border-border rounded-xl p-3.5 space-y-2">
                  <h4 className="text-xs font-bold text-secondary uppercase tracking-wider flex items-center gap-1.5">
                    <Info className="w-4 h-4 shrink-0 text-neutral" />
                    Technical Source &amp; Ingestion Diagnostics
                  </h4>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <span className="text-neutral font-medium">Diagnostic Category:</span>{' '}
                      <span className="font-mono font-bold text-primary">{selectedSourceDetail.source.failure_category || 'N/A'}</span>
                    </div>
                    <div>
                      <span className="text-neutral font-medium">HTTP Status:</span>{' '}
                      <span className="font-mono font-bold text-primary">{selectedSourceDetail.source.http_status ? `${selectedSourceDetail.source.http_status}` : 'N/A'}</span>
                    </div>
                    <div>
                      <span className="text-neutral font-medium">Attempts:</span>{' '}
                      <span className="font-semibold text-primary">{selectedSourceDetail.source.download_attempts || 0}</span>
                    </div>
                    <div>
                      <span className="text-neutral font-medium">Last Attempt:</span>{' '}
                      <span className="font-medium text-secondary">{selectedSourceDetail.source.last_attempted_at ? new Date(selectedSourceDetail.source.last_attempted_at).toLocaleString() : 'N/A'}</span>
                    </div>
                  </div>
                  {selectedSourceDetail.source.error_message && (
                    <div className="text-xs text-secondary bg-canvas p-2 rounded-lg font-mono break-all border border-border">
                      {selectedSourceDetail.source.error_message}
                    </div>
                  )}
                  {selectedSourceDetail.source.alternative_source_url && (
                    <div className="text-xs text-emerald-800 dark:text-emerald-300">
                      <strong>Alternative Provenance:</strong> {selectedSourceDetail.source.alternative_source_url}
                    </div>
                  )}
                  {selectedSourceDetail.source.upload_reason && (
                    <div className="text-xs text-secondary">
                      <strong>Upload Context:</strong> {selectedSourceDetail.source.upload_reason}
                    </div>
                  )}
                </div>
              )}

              {/* Version History */}
              {selectedSourceDetail.version_history?.length > 1 && (
                <div className="mt-4 pt-4 border-t border-border">
                  <h4 className="text-xs font-bold text-primary uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-accent" />
                    Preserved Version History
                  </h4>
                  <div className="space-y-2">
                    {selectedSourceDetail.version_history.map((ver) => (
                      <div
                        key={ver.id}
                        className={`p-2.5 rounded-xl border text-xs flex items-center justify-between ${
                          ver.id === selectedSourceDetail.source.id
                            ? 'border-accent bg-accent-light/20 font-bold'
                            : 'border-border bg-canvas text-secondary'
                        }`}
                      >
                        <div className="flex items-center gap-2">
                          <span className="font-bold">v{ver.version}</span>
                          <span className="font-mono text-[10px] text-neutral">({ver.content_hash.substring(0, 8)}...)</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-semibold">{ver.legal_review_status}</span>
                          {ver.is_active && (
                            <span className="text-[10px] bg-emerald-100 text-emerald-800 px-1.5 py-0.5 rounded font-bold">
                              Active
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Modal Actions */}
            <div className="p-4 border-t border-border bg-canvas flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                {/* Working Official Source Link */}
                {selectedSourceDetail.source.source_url && (selectedSourceDetail.source.source_url.startsWith('http://') || selectedSourceDetail.source.source_url.startsWith('https://')) && (
                  <a
                    href={selectedSourceDetail.source.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-secondary px-3 py-1.5 text-xs flex items-center gap-1.5"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                    {t('kb.openSource', 'Open Official Source')}
                  </a>
                )}

                {/* Working Stored Document View */}
                {selectedSourceDetail.source.can_view_document && (
                  <button
                    onClick={() => handleViewDocument(selectedSourceDetail.source.id)}
                    className="btn-secondary px-3 py-1.5 text-xs flex items-center gap-1.5"
                  >
                    <Eye className="w-3.5 h-3.5 text-accent" />
                    {t('kb.viewDoc', 'View Stored Document')}
                  </button>
                )}

                {/* Working Stored Document Download */}
                {selectedSourceDetail.source.can_view_document && (
                  <button
                    onClick={() => handleDownloadDocument(selectedSourceDetail.source.id, selectedSourceDetail.source.document_title)}
                    className="btn-secondary px-3 py-1.5 text-xs flex items-center gap-1.5"
                  >
                    <Download className="w-3.5 h-3.5" />
                    {t('kb.downloadDoc', 'Download Document')}
                  </button>
                )}

                {/* Direct Alternative Source Recovery Action */}
                {selectedSourceDetail.source.processing_status === 'DOWNLOAD_FAILED' && (
                  <button
                    onClick={() => {
                      const id = selectedSourceDetail.source.id;
                      setSelectedSourceDetail(null);
                      handleRecoverSource(id);
                    }}
                    className="btn-secondary px-3 py-1.5 text-xs flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 font-bold hover:border-emerald-500"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    Recover from Alternative Source
                  </button>
                )}
              </div>

              <button
                onClick={() => setSelectedSourceDetail(null)}
                className="btn-primary px-4 py-2 text-xs"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* REJECT CONFIRMATION MODAL */}
      {rejectModalSource && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md overflow-hidden border border-border animate-fade-up">
            <div className="p-6">
              <div className="w-12 h-12 rounded-2xl bg-amber-50 dark:bg-amber-950/40 flex items-center justify-center mb-4 text-amber-600 dark:text-amber-400">
                <Ban className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-primary mb-2 tracking-tight">Reject Legal Document</h3>
              <p className="text-secondary font-medium mb-4 text-sm leading-relaxed">
                Rejecting <span className="font-bold text-primary">{rejectModalSource.document_title}</span> will
                prevent it from being used in compliance RAG retrieval and remove its vectorized chunks from ChromaDB.
              </p>
              <div className="mb-4">
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  Reason for Rejection (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Subsumed by newer notification, Draft not notified, etc."
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-xs font-medium text-primary focus:outline-none focus:border-accent"
                />
              </div>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setRejectModalSource(null)}
                  className="btn-secondary flex-1 px-4 py-2 text-sm"
                >
                  Cancel
                </button>
                <button
                  onClick={handleConfirmReject}
                  className="flex-1 px-4 py-2 bg-amber-600 text-white rounded-xl hover:bg-amber-700 transition-colors font-bold text-sm shadow-sm"
                >
                  Confirm Rejection
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* DELETE MODAL */}
      {deleteConfirm && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-md overflow-hidden border border-border animate-fade-up">
            <div className="p-6">
              <div className="w-12 h-12 rounded-2xl bg-red-50 dark:bg-red-950/40 flex items-center justify-center mb-4 text-red-600 dark:text-red-400">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-primary mb-2 tracking-tight">Delete Legal Document?</h3>
              <p className="text-secondary font-medium mb-4 text-sm leading-relaxed">
                Permanently delete <span className="font-bold text-primary">{deleteConfirm.title}</span>, its
                physical storage files, and all vector embeddings from ChromaDB.
              </p>
              <div className="flex gap-3 w-full">
                <button
                  onClick={() => setDeleteConfirm(null)}
                  className="btn-secondary flex-1 px-4 py-2 text-sm"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDeleteSource}
                  className="flex-1 px-4 py-2 bg-red-600 text-white rounded-xl hover:bg-red-700 transition-colors font-bold text-sm shadow-sm"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 5: SAFE MANUAL UPLOAD MODAL */}
      {isManualUploadModalOpen && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-surface rounded-2xl shadow-[var(--shadow-lift)] w-full max-w-2xl overflow-hidden border border-border animate-fade-up max-h-[90vh] flex flex-col">
            <div className="p-5 border-b border-border flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400">
                  <UploadCloud className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-primary tracking-tight">
                    {t('kb.uploadLegalDoc', 'Upload Official Legal Document')}
                  </h3>
                  <p className="text-xs text-secondary font-medium">
                    {t('kb.uploadDocSubtitle', 'Upload a missing or offline legal instrument to the knowledge base')}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setIsManualUploadModalOpen(false)}
                className="text-neutral hover:text-primary p-1 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitManualUpload} className="p-6 overflow-y-auto space-y-4 text-xs font-medium">
              {/* Legal Review Guardrail Notice */}
              <div className="bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-xl p-3 flex items-start gap-2.5">
                <Info className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                <p className="text-xs text-amber-800 dark:text-amber-300 font-medium">
                  <strong>{t('kb.legalReviewNote', 'Legal Review Notice')}:</strong>{' '}
                  {t('kb.legalReviewNoteDesc', 'Uploaded documents are text-extracted and placed in Pending Legal Review. They are NEVER automatically approved or indexed without administrator verification.')}
                </p>
              </div>

              {manualUploadError && (
                <div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{manualUploadError}</span>
                </div>
              )}

              {/* PDF File Picker */}
              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  Legal Instrument PDF File *
                </label>
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={(e) => {
                    if (e.target.files && e.target.files[0]) {
                      setManualUploadForm({ ...manualUploadForm, file: e.target.files[0] });
                    }
                  }}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent text-xs file:mr-3 file:py-1 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-accent file:text-white hover:file:bg-accent-hover cursor-pointer"
                  required
                />
                <p className="text-[11px] text-neutral mt-1">Supported format: PDF up to 50MB. File is verified using %PDF- magic bytes and SHA-256 hashed.</p>
              </div>

              {/* Title & Authority */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.docTitle', 'Document Title')} *
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Payment of Gratuity Act, 1972"
                    value={manualUploadForm.document_title}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, document_title: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.issuingAuthority', 'Issuing Authority / Ministry')}
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Ministry of Labour & Employment"
                    value={manualUploadForm.authority}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, authority: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
              </div>

              {/* Jurisdiction & Document Type */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.jurisdiction', 'Jurisdiction')} *
                  </label>
                  <select
                    value={manualUploadForm.jurisdiction}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, jurisdiction: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  >
                    <option value="Central">Central (India)</option>
                    <option value="State">State Jurisdiction</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.region', 'State / Region')}
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Maharashtra, Karnataka, Delhi"
                    value={manualUploadForm.jurisdiction_region}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, jurisdiction_region: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.docType', 'Document Type')} *
                  </label>
                  <select
                    value={manualUploadForm.document_type}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, document_type: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  >
                    <option value="Act">Act / Enactment</option>
                    <option value="Rules">Rules / Regulations</option>
                    <option value="Notification">Gazette Notification</option>
                    <option value="Amendment">Amendment</option>
                    <option value="Code">Labour Code</option>
                    <option value="Order">Executive Order</option>
                  </select>
                </div>
              </div>

              {/* Gazette Number & Original URL */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.gazetteNo', 'Gazette / Notification Number')}
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. S.O. 1234(E) or Act No. 39 of 1972"
                    value={manualUploadForm.gazette_notification_number}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, gazette_notification_number: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    Original Source URL (If known)
                  </label>
                  <input
                    type="url"
                    placeholder="https://labour.gov.in/..."
                    value={manualUploadForm.source_url}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, source_url: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent font-mono text-xs"
                  />
                </div>
              </div>

              {/* Publication Date & Effective Date */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.pubDate', 'Publication Date')}
                  </label>
                  <input
                    type="date"
                    value={manualUploadForm.publication_date}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, publication_date: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                    {t('kb.effDate', 'Effective Date')}
                  </label>
                  <input
                    type="date"
                    value={manualUploadForm.effective_date}
                    onChange={(e) => setManualUploadForm({ ...manualUploadForm, effective_date: e.target.value })}
                    className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                  />
                </div>
              </div>

              {/* Reason for Manual Upload */}
              <div>
                <label className="block text-xs font-bold text-neutral uppercase tracking-wider mb-1">
                  {t('kb.uploadReason', 'Reason for Manual Upload')}
                </label>
                <input
                  type="text"
                  placeholder="e.g. Official government download failed due to 404 / portal downtime"
                  value={manualUploadForm.upload_reason}
                  onChange={(e) => setManualUploadForm({ ...manualUploadForm, upload_reason: e.target.value })}
                  className="w-full bg-canvas border border-border rounded-xl px-3 py-2 text-primary focus:outline-none focus:border-accent"
                />
              </div>

              <div className="pt-4 border-t border-border flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setIsManualUploadModalOpen(false)}
                  className="btn-secondary px-4 py-2"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmittingManualUpload}
                  className="btn-primary px-5 py-2 flex items-center gap-2"
                >
                  {isSubmittingManualUpload ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Uploading & Extracting...
                    </>
                  ) : (
                    <>
                      <FileUp className="w-4 h-4" />
                      Upload & Place in Review
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
