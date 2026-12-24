export type Severity = 'critical' | 'high' | 'medium' | 'low';

export interface Rule {
  rule_id: string;
  title: string;
  authority: string;
  jurisdiction: string;
  obligation?: string;
  category?: string;
  source_url?: string;
  source_quote?: string;
  status?: string;
  applies_to?: string[];
  sector_tags?: string[];
  rule_type?: string;
  effective_date?: string;
  fetched_at?: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface EvidenceItem {
  excerpt?: string;
  source_url?: string;
  source_reference?: string;
  explanation?: string;
}

export interface Finding {
  finding_id: string;
  check_id?: string;
  rule_id?: string;
  severity: Severity;
  status?: string;
  file_path?: string;
  summary?: string;
  recommended_action?: string;
  requires_human_review?: boolean;
  evidence?: EvidenceItem[];
}

export interface DocumentFinding {
  finding_type: string;
  severity: Severity;
  rule_id: string;
  rule_title?: string;
  explanation: string;
  document_excerpt?: string;
  rule_excerpt?: string;
  source_url?: string;
  clause_reference?: string;
  authority?: string;
  requires_human_review: boolean;
}

export interface DocumentCheckResult {
  check_id: string;
  filename: string;
  character_count: number;
  rules_considered: number;
  findings: DocumentFinding[];
  requires_human_review: boolean;
  disclaimer: string;
  analysis_mode?: string;
  fallback_banner?: string;
}

export interface OrgProfile {
  legal_name: string;
  sector: string;
  turnover_band: string;
  size_class: 'micro' | 'small' | 'medium' | 'large';
  product_type: string;
  handles_personal_data: boolean;
  handles_payments: boolean;
  uses_cloud: boolean;
  exports: boolean;
}

export interface ScanAnalysis {
  check_id: string;
  title: string;
  severity: Severity;
  category: string;
  files: string[];
  occurrences: number;
  explanation: string;
  remediation?: string;
  requires_human_review: boolean;
}

export type View =
  | 'login'
  | 'rules'
  | 'analyse'
  | 'sources'
  | 'ml'
  | 'scan'
  | 'review'
  | 'security';

export interface SourceAuthorityConfig {
  authority: string;
  base_url?: string;
  urls: string[];
}

export interface SourceFetchLogEntry {
  fetched_at: string;
  authority: string;
  url: string;
  status: string;
  error?: string;
  content_type?: string;
  chars?: string;
}

export interface SourceCatalogResponse {
  authorities: SourceAuthorityConfig[];
  latest_fetch_log: SourceFetchLogEntry[];
  cached_file_count: number;
}

export interface ScrapeUrlResponse {
  source_id: string;
  url: string;
  resolved_pdf_url?: string | null;
  title: string;
  chars: number;
  prompt_injection_hits: number;
  preview: string;
}

export type ClauseLabel = 'obligation' | 'threshold' | 'definition' | 'procedure' | 'other';

export interface MlDatasetStats {
  total: number;
  reviewed: number;
  unreviewed: number;
  label_distribution: Record<string, number>;
}

export interface GoldEvaluationSummary {
  generated_at?: string;
  rules_evaluated: number;
  cases: number;
  precision: number;
  recall: number;
  f1: number;
  top1_accuracy: number;
}

export interface MlStatusResponse {
  base_model: string;
  reranker_model: string;
  labels: ClauseLabel[];
  default_mode: string;
  safety_boundary: string;
  gpu_available: boolean;
  weights: { phase3a: boolean; phase3b: boolean };
  datasets: { phase3a: MlDatasetStats; phase3b: MlDatasetStats };
  verified_metrics: { phase3a: Record<string, unknown> | null; phase3b: Record<string, unknown> | null };
  gold_evaluation: GoldEvaluationSummary | null;
}

export interface MlClassifyResponse {
  label: ClauseLabel;
  score: number;
  mode: string;
  routing_only: boolean;
}

export interface MlDraftItem {
  index: number;
  text: string;
  label: ClauseLabel;
  source_url: string;
  labeller: string;
  reviewed: boolean;
}

export interface MlDraftListResponse {
  dataset: 'phase3a' | 'phase3b';
  total_rows: number;
  filtered_total: number;
  reviewed_count: number;
  unreviewed_count: number;
  items: MlDraftItem[];
}

export interface AuditTrailResponse {
  organisation_id: string;
  model_runs: Array<{
    run_id: string;
    model_id: string;
    prompt_version: string;
    evaluation_scores: Record<string, unknown> | null;
    created_at: string | null;
  }>;
  review_decisions: Array<{
    decision_id: string;
    finding_id: string;
    decision: string;
    reviewer_id: string;
    created_at: string | null;
  }>;
  document_versions: Array<{
    version_id: string;
    document_id: string;
    version_label: string;
    extraction_status: string;
    retrieval_timestamp: string | null;
  }>;
}

export interface RetentionPolicy {
  database: string;
  upload_retention_days: number;
  audit_retention_days: number;
  immutable_records: string[];
}

export interface BackupVerifyResponse {
  backup: {
    backup_path: string;
    sha256: string;
    size_bytes: number;
    created_at: string;
  };
  verification: {
    ok: boolean;
    integrity: string;
    sha256: string;
    tables: Record<string, number>;
  };
}
