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

export type View = 'login' | 'rules' | 'analyse' | 'scan' | 'review';
