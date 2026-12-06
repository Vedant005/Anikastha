export type SeverityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
export type FindingCategory = "CODE_SECURITY" | "DEPENDENCY_CVE" | "LICENSE";
export type ReviewStatus = "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED" | "CANCELLED";
export type ReviewVerdict = "APPROVE" | "COMMENT" | "REQUEST_CHANGES";

export interface Policy {
  id: string;
  repository_id: string;
  fail_on_severity: SeverityLevel;
  block_prohibited_licenses: boolean;
  prohibited_licenses: string[];
  auto_request_changes: boolean;
  updated_at: string;
}

export interface Repository {
  id: string;
  github_repo_id: number;
  name?: string;
  private?: boolean;
  full_name: string;
  installation_id: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  policy?: Policy;
}

export interface Finding {
  id: string;
  review_run_id: string;
  category: FindingCategory;
  severity: SeverityLevel;
  title: string;
  description: string;
  file_path: string;
  line_start?: number;
  line_end?: number;
  line_number?: number;
  rule_id?: string;
  message?: string;
  verified?: boolean;
  code_snippet?: string;
  suggestion_markdown?: string;
  cve_id?: string;
  package_name?: string;
  current_version?: string;
  fixed_version?: string;
  review_id?: string;
  is_verified: boolean;
  verification_reason?: string;
  published_inline: boolean;
  created_at: string;
}

export interface User {
  id: string;
  github_user_id: number;
  username: string;
  name: string | null;
  email: string | null;
  avatar_url: string | null;
  created_at: string;
  installation_ids: number[];
}

export interface AuthConfig {
  oauth_configured: boolean;
  client_id?: string | null;
  github_app_url: string;
  is_dev_mode: boolean;
}

export interface ReviewRun {
  id: string;
  repository_id: string;
  pull_number: number;
  commit_sha: string;
  title: string;
  pr_author: string;
  status: ReviewStatus;
  verdict?: ReviewVerdict;
  total_findings: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  summary_markdown?: string;
  error_message?: string;
  execution_time_ms?: number;
  started_at?: string;
  completed_at?: string;
  created_at: string;
  findings?: Finding[];
  pr_number?: number;
  summary?: string;
}
