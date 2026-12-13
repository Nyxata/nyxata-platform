export type ThreatType =
  | "PROMPT_INJECTION"
  | "PII_LEAK"
  | "JAILBREAK"
  | "TOXICITY";

export type RuleAction = "BLOCK" | "REDACT" | "ALERT" | "LOG";

export type SeverityLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export type ScanVerdict = "SAFE" | "BLOCKED" | "FLAGGED" | "REDACTED";

export interface SecurityRule {
  id: string;
  name: string;
  rule_type: ThreatType;
  action: RuleAction;
  severity: SeverityLevel;
  threshold: number;
  is_enabled: boolean;
  configuration: Record<string, unknown>;
  organization_id: string;
  created_at: string;
  updated_at: string;
}

export interface ThreatDetectionItem {
  threat_type: string;
  confidence: number;
  description: string;
  redacted_content?: string;
}

export interface ScanResult {
  scan_id: string;
  verdict: ScanVerdict;
  threat_score: number;
  detected_threats: ThreatDetectionItem[];
  sanitized_prompt?: string;
  latency_ms: number;
}

export interface ThreatScanHistoryItem {
  id: string;
  prompt_hash: string;
  verdict: ScanVerdict;
  threat_score: number;
  detected_threats: unknown;
  latency_ms: number;
  created_at: string;
}

export interface ExposureSeverityBreakdown {
  low: number;
  medium: number;
  high: number;
  critical: number;
}

export interface DailyActivityTimelineItem {
  date: string;
  total_prompts: number;
  allowed_prompts: number;
  blocked_prompts: number;
  redacted_prompts: number;
  restricted_content_prompts: number;
  average_threat_score: number;
}

export interface EmployeeRecentScanItem {
  id: string;
  prompt_hash: string;
  verdict: string;
  threat_score: number;
  detected_threats_count: number;
  categories: string[];
  max_severity: SeverityLevel;
  latency_ms: number;
  created_at?: string;
  model_used?: string;
}

export interface EmployeeAnalyticsData {
  employee_id: string;
  employee_email: string;
  organization_id: string;
  time_period: string;
  start_date?: string | null;
  end_date?: string | null;
  total_prompts: number;
  blocked_prompts: number;
  redacted_prompts: number;
  allowed_prompts: number;
  prompts_containing_restricted_content: number;
  data_leak_prevention_percentage: number;
  prevention_percentage_formula: string;
  prevention_metric_explanation: string;
  limitation_disclaimer: string;
  exposure_severity_breakdown: ExposureSeverityBreakdown;
  findings_severity_breakdown: Record<string, number>;
  threat_categories: Record<string, number>;
  daily_timeline: DailyActivityTimelineItem[];
  recent_activity: EmployeeRecentScanItem[];
}
