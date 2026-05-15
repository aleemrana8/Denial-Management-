export interface Claim {
  id: number;
  claim_id: string;
  patient_id: string;
  patient_name: string | null;
  provider_npi: string;
  provider_name: string | null;
  payer_id: string;
  payer_name: string | null;
  primary_icd10: string;
  cpt_code: string;
  cpt_description: string | null;
  billed_amount: number;
  allowed_amount: number | null;
  paid_amount: number | null;
  service_date: string;
  submission_date: string | null;
  claim_status: string;
  is_denied: boolean;
  denial_code: string | null;
  denial_category: string | null;
  denial_reason: string | null;
  predicted_outcome: string | null;
  prediction_confidence: number | null;
  predicted_denial_category: string | null;
  ptl_risk_score: number | null;
  ai_recommendation: string | null;
  created_at: string;
}

export interface PaginatedClaims {
  items: Claim[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface KPIData {
  total_claims: number;
  denied_claims: number;
  denial_rate: number;
  total_billed: number;
  total_collected: number;
  collection_rate: number;
  avg_processing_days: number;
  pending_claims: number;
  high_risk_claims: number;
  ai_accuracy: number;
}

export interface DenialTrend {
  month: string;
  total: number;
  denied: number;
  rate: number;
}

export interface DenialCategory {
  category: string;
  count: number;
  percentage: number;
  amount: number;
}

export interface ARBucket {
  bucket: string;
  count: number;
  amount: number;
  percentage: number;
}

export interface PTLItem {
  claim_id: string;
  patient_id: string;
  payer_name: string;
  cpt_code: string;
  primary_icd10: string;
  billed_amount: number;
  ptl_risk_score: number;
  predicted_outcome: string;
  predicted_denial_category: string;
  ai_recommendation: string;
}

export interface PredictionResult {
  claim_id: string;
  prediction: string;
  confidence: number;
  denial_category: string | null;
  denial_code: string | null;
  risk_score: number;
  risk_factors: string[];
  recommendation: string;
  shap_values: Record<string, number> | null;
}

export interface WorkflowNode {
  id: string;
  label: string;
  description: string;
  status: 'idle' | 'active' | 'complete' | 'error';
  type: 'input' | 'process' | 'decision' | 'output';
}

export interface WorkflowEdge {
  source: string;
  target: string;
  label?: string;
  animated?: boolean;
}

export interface DenialRecord {
  id: number;
  claim_id: string;
  denial_code: string;
  denial_category: string;
  denial_reason: string;
  denied_amount: number;
  status: string;
  assigned_to: string | null;
  appeal_date: string | null;
  resolved_date: string | null;
  created_at: string;
}

export interface DenialSummary {
  total_denials: number;
  open: number;
  in_appeal: number;
  resolved: number;
  total_denied_amount: number;
  total_recovered: number;
  recovery_rate: number;
}

export interface Practice {
  id: number;
  name: string;
  npi: string;
  tax_id: string;
  specialty: string;
  onboarding_status: string;
  edi_setup: boolean;
  contact_email: string;
  created_at: string;
}

export interface Notification {
  id: number;
  title: string;
  message: string;
  notification_type: string;
  severity: string;
  is_read: boolean;
  link: string | null;
  created_at: string;
}

export interface AISuggestion {
  id: number;
  claim_id: string;
  suggestion_type: string;
  summary: string;
  corrective_steps: string | null;
  corrected_fields: Record<string, unknown> | null;
  confidence: number;
  status: string;
  created_at: string;
}

export interface ValidationResult {
  is_valid: boolean;
  errors: Array<{ rule: string; message: string; severity: string; field: string }>;
  warnings: Array<{ rule: string; message: string; field: string }>;
  risk_score: number;
  rules_checked: number;
  rules_passed: number;
  rules_failed: number;
  error_count: number;
  warning_count: number;
}

export interface ModelInfo {
  name: string;
  filename: string;
  description: string;
  exists: boolean;
  size_bytes: number;
  has_metrics: boolean;
}

export interface ExperimentRecord {
  experiment_id: string;
  name: string;
  model_type: string;
  params: Record<string, unknown>;
  metrics: Record<string, number>;
  timestamp: string;
}
