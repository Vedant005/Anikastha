"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  GitPullRequest,
  FolderGit2,
  Sliders,
  Search,
  ChevronDown,
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  ArrowUpRight,
  Clock,
  GitCommit,
  FileCode2,
  Sparkles,
  Lock,
  Terminal,
  BarChart2,
} from "lucide-react";

interface MockPR {
  id: string;
  number: number;
  title: string;
  repo: string;
  author: string;
  timeAgo: string;
  verdict: "REQUEST_CHANGES" | "APPROVE";
  severity: "CRITICAL" | "HIGH" | "NONE";
  tag: string;
  statusGroup: "action" | "passed";
  executionMs: number;
  stages: { ingest: string; ast: string; langgraph: string; publish: string };
  file: string;
  lineRange: string;
  confidence: string;
  findingTitle: string;
  findingSummary: string;
  vulnerableCode: string;
  suggestedCode: string;
}

const MOCK_PRS: MockPR[] = [
  {
    id: "pr-42",
    number: 42,
    title: "feat: session token deserialization & OAuth callback",
    repo: "Vedant005/secure-api",
    author: "vedant-dev",
    timeAgo: "2m ago",
    verdict: "REQUEST_CHANGES",
    severity: "CRITICAL",
    tag: "CWE-502",
    statusGroup: "action",
    executionMs: 8010,
    stages: {
      ingest: "140ms",
      ast: "1.12s",
      langgraph: "6.34s",
      publish: "410ms",
    },
    file: "app/services/session.py",
    lineRange: "Lines 15–16",
    confidence: "0.98",
    findingTitle: "Unsafe Deserialization via pickle.loads",
    findingSummary:
      "Tree-sitter detected sink pickle.loads(payload) on untrusted token bytes without HMAC verification.",
    vulnerableCode: "session_obj = pickle.loads(payload)",
    suggestedCode: "session_obj = UserSession.model_validate_json(payload)",
  },
  {
    id: "pr-41",
    number: 41,
    title: "chore: update YAML parser & config loader",
    repo: "Vedant005/secure-api",
    author: "alex-sec",
    timeAgo: "18m ago",
    verdict: "REQUEST_CHANGES",
    severity: "HIGH",
    tag: "CVE-2020-14343",
    statusGroup: "action",
    executionMs: 5420,
    stages: {
      ingest: "110ms",
      ast: "890ms",
      langgraph: "4.10s",
      publish: "320ms",
    },
    file: "requirements.txt",
    lineRange: "Line 14",
    confidence: "0.99",
    findingTitle: "PyYAML 5.3.1 Arbitrary Code Execution",
    findingSummary:
      "OSV.dev matched PyYAML==5.3.1 against CVE-2020-14343 (CVSS 9.8). Upgrade to >=5.4.",
    vulnerableCode: "PyYAML==5.3.1",
    suggestedCode: "PyYAML>=6.0.1",
  },
  {
    id: "pr-40",
    number: 40,
    title: "fix: enforce constant-time HMAC webhook digest",
    repo: "Vedant005/Anikastha",
    author: "vedant-dev",
    timeAgo: "1h ago",
    verdict: "APPROVE",
    severity: "NONE",
    tag: "0 findings",
    statusGroup: "passed",
    executionMs: 4180,
    stages: {
      ingest: "95ms",
      ast: "640ms",
      langgraph: "3.15s",
      publish: "295ms",
    },
    file: "app/core/security.py",
    lineRange: "Lines 22–31",
    confidence: "0.96",
    findingTitle: "All Security & Hunk Checks Passed",
    findingSummary:
      "Red-Team Verifier confirmed hmac.compare_digest() usage prevents timing side-channel attacks.",
    vulnerableCode: "# Verified constant-time comparison",
    suggestedCode: "return hmac.compare_digest(expected_sig, signature_header)",
  },
  {
    id: "pr-39",
    number: 39,
    title: "refactor: parameterize repository lookup queries",
    repo: "Vedant005/Vikara",
    author: "priya-eng",
    timeAgo: "3h ago",
    verdict: "APPROVE",
    severity: "NONE",
    tag: "0 findings",
    statusGroup: "passed",
    executionMs: 3920,
    stages: {
      ingest: "88ms",
      ast: "580ms",
      langgraph: "2.98s",
      publish: "272ms",
    },
    file: "app/api/v1/repositories.py",
    lineRange: "Lines 44–58",
    confidence: "0.97",
    findingTitle: "SQLAlchemy 2.0 Parameterized Query Verified",
    findingSummary:
      "No raw SQL string interpolation detected. All user inputs bound via select().where().",
    vulnerableCode: "# Verified SQLAlchemy 2.0 ORM binding",
    suggestedCode: "stmt = select(Repository).where(Repository.id == repo_id)",
  },
];

const MOCK_REPOS = [
  {
    name: "Vedant005/secure-api",
    lang: "Python / FastAPI",
    scans: 68,
    status: "ACTIVE",
    policy: "STRICT (HIGH+)",
  },
  {
    name: "Vedant005/Anikastha",
    lang: "TypeScript / Next.js",
    scans: 49,
    status: "ACTIVE",
    policy: "STRICT (HIGH+)",
  },
  {
    name: "Vedant005/Vikara",
    lang: "Python / LangGraph",
    scans: 25,
    status: "ACTIVE",
    policy: "CRITICAL ONLY",
  },
];

export function DashboardMockup({
  onOpenConsole,
}: {
  onOpenConsole?: () => void;
}) {
  const [navSection, setNavSection] = useState<
    "reviews" | "repos" | "policies"
  >("reviews");
  const [filter, setFilter] = useState<"all" | "action" | "passed">("all");
  const [selectedPrId, setSelectedPrId] = useState<string>("pr-42");
  const [selectedRepoFilter, setSelectedRepoFilter] = useState<string | null>(
    null,
  );
  const [policyStrict, setPolicyStrict] = useState(true);
  const [policyBlockLicense, setPolicyBlockLicense] = useState(true);

  const filteredPrs = MOCK_PRS.filter((pr) => {
    if (filter !== "all" && pr.statusGroup !== filter) return false;
    if (selectedRepoFilter && pr.repo !== selectedRepoFilter) return false;
    return true;
  });

  const selectedPr =
    MOCK_PRS.find((p) => p.id === selectedPrId) ||
    filteredPrs[0] ||
    MOCK_PRS[0];

  const actionPrs = filteredPrs.filter((p) => p.statusGroup === "action");
  const passedPrs = filteredPrs.filter((p) => p.statusGroup === "passed");

  return (
    <section className="px-4 sm:px-8 pt-2 pb-12 max-w-6xl mx-auto w-full">
      <div className="flex items-center justify-between mb-3 px-1">
        <div className="flex items-center gap-2 text-[11px] font-mono text-[var(--ink-muted)]">
          <span className="w-2 h-2 rounded-full bg-[var(--ink-primary)] animate-pulse" />
          <span className="uppercase tracking-wider font-medium text-[var(--ink-secondary)]">
            Console Preview // Interactive Workspace
          </span>
        </div>
        <span className="hidden sm:inline text-[11px] font-mono text-[var(--ink-muted)]">
          Click rows, filters, or sidebar tabs to inspect
        </span>
      </div>

      <div className="relative rounded-md border border-[var(--hairline-strong)] bg-[var(--canvas)] shadow-[0_24px_70px_-15px_rgba(20,19,16,0.16)] dark:shadow-[0_24px_80px_-15px_rgba(0,0,0,0.75)] overflow-hidden">
        <div className="h-10 border-b border-[var(--hairline)] bg-[var(--surface)] px-3.5 flex items-center justify-between gap-4 select-none">
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full border border-[var(--hairline-strong)] bg-[var(--canvas)]" />
              <span className="w-2.5 h-2.5 rounded-full border border-[var(--hairline-strong)] bg-[var(--canvas)]" />
              <span className="w-2.5 h-2.5 rounded-full border border-[var(--hairline-strong)] bg-[var(--canvas)]" />
            </div>
            <div className="hidden sm:flex items-center gap-1.5 ml-3 text-[11px] font-mono text-[var(--ink-muted)]">
              <Lock className="w-3 h-3" />
              <span>app.anikastha.dev</span>
              <span>/</span>
              <span className="text-[var(--ink-primary)] font-medium">
                {selectedRepoFilter || "all-repositories"}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span className="hidden md:inline-flex items-center gap-1.5 px-2 py-0.5 rounded-xs border border-[var(--hairline)] bg-[var(--canvas)] text-[10px] font-mono text-[var(--ink-secondary)]">
              <span className="w-1.5 h-1.5 rounded-full bg-[var(--ink-primary)]" />
              SSE STREAM: CONNECTED
            </span>
            {onOpenConsole ? (
              <button
                type="button"
                onClick={onOpenConsole}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-xs bg-[var(--ink-primary)] text-[var(--canvas)] text-[10px] font-mono font-medium hover:opacity-90 transition-opacity cursor-pointer"
              >
                <span>Open Full Console</span>
                <ArrowUpRight className="w-3 h-3" />
              </button>
            ) : (
              <Link
                href="/"
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-xs bg-[var(--ink-primary)] text-[var(--canvas)] text-[10px] font-mono font-medium hover:opacity-90 transition-opacity"
              >
                <span>Open Full Console</span>
                <ArrowUpRight className="w-3 h-3" />
              </Link>
            )}
          </div>
        </div>

        <div className="flex min-h-[560px] max-h-[780px] overflow-hidden text-left">
          <aside className="w-52 hidden md:flex flex-col justify-between border-r border-[var(--hairline)] bg-[var(--surface)] select-none flex-shrink-0">
            <div className="p-3 space-y-4">
              <div className="flex items-center justify-between p-1.5 rounded-sm border border-[var(--hairline)] bg-[var(--canvas)]">
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-5 h-5 rounded-xs bg-[var(--ink-primary)] text-[var(--canvas)] flex items-center justify-center font-mono font-bold text-[10px]">
                    A
                  </div>
                  <div className="min-w-0">
                    <div className="text-[11px] font-semibold tracking-tight leading-none truncate">
                      ANIKASTHA
                    </div>
                    <div className="text-[9px] font-mono text-[var(--ink-muted)] mt-0.5">
                      pro-workspace
                    </div>
                  </div>
                </div>
                <ChevronDown className="w-3 h-3 text-[var(--ink-muted)]" />
              </div>

              <div className="flex items-center justify-between px-2 py-1.5 rounded-sm border border-[var(--hairline)] bg-[var(--canvas)] text-[11px] font-mono text-[var(--ink-muted)]">
                <span className="flex items-center gap-1.5">
                  <Search className="w-3 h-3" />
                  <span>Filter PRs...</span>
                </span>
                <span className="text-[9px] px-1 border border-[var(--hairline)] rounded-xs">
                  ⌘K
                </span>
              </div>

              <div className="space-y-0.5">
                <div className="px-2 pb-1 text-[9.5px] font-mono uppercase tracking-wider text-[var(--ink-muted)]">
                  Workspace
                </div>
                <button
                  type="button"
                  onClick={() => setNavSection("reviews")}
                  className={`w-full flex items-center justify-between px-2 py-1.5 rounded-sm text-xs transition-colors cursor-pointer ${
                    navSection === "reviews"
                      ? "bg-[var(--surface-subtle)] text-[var(--ink-primary)] font-medium border border-[var(--hairline)]"
                      : "text-[var(--ink-secondary)] hover:bg-[var(--surface-subtle)]"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <GitPullRequest className="w-3.5 h-3.5" />
                    <span>Reviews</span>
                  </span>
                  <span className="text-[9px] font-mono px-1 py-0.2 border border-[var(--hairline)] rounded-xs bg-[var(--canvas)]">
                    LIVE
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => setNavSection("repos")}
                  className={`w-full flex items-center justify-between px-2 py-1.5 rounded-sm text-xs transition-colors cursor-pointer ${
                    navSection === "repos"
                      ? "bg-[var(--surface-subtle)] text-[var(--ink-primary)] font-medium border border-[var(--hairline)]"
                      : "text-[var(--ink-secondary)] hover:bg-[var(--surface-subtle)]"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <FolderGit2 className="w-3.5 h-3.5" />
                    <span>Repositories</span>
                  </span>
                  <span className="text-[10px] font-mono text-[var(--ink-muted)]">
                    3
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => setNavSection("policies")}
                  className={`w-full flex items-center justify-between px-2 py-1.5 rounded-sm text-xs transition-colors cursor-pointer ${
                    navSection === "policies"
                      ? "bg-[var(--surface-subtle)] text-[var(--ink-primary)] font-medium border border-[var(--hairline)]"
                      : "text-[var(--ink-secondary)] hover:bg-[var(--surface-subtle)]"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <Sliders className="w-3.5 h-3.5" />
                    <span>Security Policies</span>
                  </span>
                </button>
              </div>

              <div className="space-y-1 pt-1">
                <div className="px-2 flex items-center justify-between text-[9.5px] font-mono uppercase tracking-wider text-[var(--ink-muted)]">
                  <span>Repositories</span>
                  {selectedRepoFilter && (
                    <button
                      type="button"
                      onClick={() => setSelectedRepoFilter(null)}
                      className="text-[9px] underline hover:text-[var(--ink-primary)] cursor-pointer"
                    >
                      reset
                    </button>
                  )}
                </div>
                {MOCK_REPOS.map((repo) => {
                  const shortName = repo.name.split("/")[1];
                  const isActive = selectedRepoFilter === repo.name;
                  return (
                    <button
                      key={repo.name}
                      type="button"
                      onClick={() => {
                        setNavSection("reviews");
                        setSelectedRepoFilter(isActive ? null : repo.name);
                      }}
                      className={`w-full flex items-center justify-between px-2 py-1 rounded-sm text-[11px] font-mono transition-colors cursor-pointer ${
                        isActive
                          ? "bg-[var(--ink-primary)] text-[var(--canvas)]"
                          : "text-[var(--ink-secondary)] hover:bg-[var(--surface-subtle)]"
                      }`}
                    >
                      <span className="flex items-center gap-1.5 truncate">
                        <span
                          className={`w-1.5 h-1.5 rounded-full ${
                            isActive
                              ? "bg-[var(--canvas)]"
                              : "bg-[var(--ink-primary)]"
                          }`}
                        />
                        <span className="truncate">{shortName}</span>
                      </span>
                      <span className="text-[9px] opacity-70">
                        {repo.scans}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="p-3 border-t border-[var(--hairline)] space-y-1.5">
              <div className="flex items-center justify-between text-[10px] font-mono text-[var(--ink-muted)]">
                <span>Monthly Quota</span>
                <span className="tabular-nums text-[var(--ink-primary)]">
                  142 / 600
                </span>
              </div>
              <div className="w-full h-1.5 bg-[var(--canvas)] border border-[var(--hairline)] rounded-full overflow-hidden">
                <div className="h-full bg-[var(--ink-primary)] w-[24%]" />
              </div>
            </div>
          </aside>

          <div className="flex-1 min-w-0 bg-[var(--canvas)] flex flex-col overflow-y-auto">
            {navSection === "reviews" && (
              <>
                <div className="px-4 py-2.5 border-b border-[var(--hairline)] bg-[var(--surface)] flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-[var(--ink-primary)]">
                      Pull Request Security Audits
                    </span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 border border-[var(--hairline)] rounded-xs bg-[var(--canvas)] text-[var(--ink-muted)]">
                      {filteredPrs.length} runs
                    </span>
                  </div>

                  <div className="flex items-center gap-1 text-[10.5px] font-mono">
                    {(
                      [
                        { key: "all", label: "All" },
                        { key: "action", label: "Action Required" },
                        { key: "passed", label: "Approved" },
                      ] as const
                    ).map((f) => (
                      <button
                        key={f.key}
                        type="button"
                        onClick={() => setFilter(f.key)}
                        className={`px-2 py-0.5 rounded-xs border transition-colors cursor-pointer ${
                          filter === f.key
                            ? "bg-[var(--ink-primary)] text-[var(--canvas)] border-[var(--ink-primary)]"
                            : "bg-[var(--canvas)] text-[var(--ink-secondary)] border-[var(--hairline)] hover:text-[var(--ink-primary)]"
                        }`}
                      >
                        {f.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="p-4 pb-2">
                  <div className="border border-[var(--hairline)] bg-[var(--surface)] p-3.5 rounded-sm dot-grain-texture space-y-2.5">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5 text-[10px] font-mono text-[var(--ink-muted)]">
                          <span className="uppercase">Selected Audit</span>
                          <span>&bull;</span>
                          <span className="text-[var(--ink-secondary)]">
                            {selectedPr.repo}
                          </span>
                          <span>&bull;</span>
                          <span>PR #{selectedPr.number}</span>
                        </div>
                        <div className="text-sm font-semibold text-[var(--ink-primary)] truncate mt-0.5">
                          {selectedPr.title}
                        </div>
                      </div>
                      <span
                        className={`flex-shrink-0 px-2 py-0.5 text-[10px] font-mono font-semibold rounded-xs border ${
                          selectedPr.verdict === "REQUEST_CHANGES"
                            ? "bg-[var(--signal-red-bg)] text-[var(--signal-red)] border-[var(--signal-red-border)]"
                            : "bg-[var(--canvas)] text-[var(--ink-primary)] border-[var(--hairline)]"
                        }`}
                      >
                        {selectedPr.verdict}
                      </span>
                    </div>

                    <div className="grid grid-cols-4 gap-1.5 pt-1 text-[10px] font-mono">
                      {[
                        { label: "1. Ingest", val: selectedPr.stages.ingest },
                        { label: "2. AST/OSV", val: selectedPr.stages.ast },
                        {
                          label: "3. LangGraph",
                          val: selectedPr.stages.langgraph,
                        },
                        { label: "4. Publish", val: selectedPr.stages.publish },
                      ].map((s) => (
                        <div
                          key={s.label}
                          className="px-2 py-1 rounded-xs border border-[var(--hairline)] bg-[var(--canvas)] flex items-center justify-between"
                        >
                          <span className="text-[var(--ink-muted)] truncate">
                            {s.label}
                          </span>
                          <span className="text-[var(--ink-primary)] font-medium tabular-nums">
                            {s.val}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="px-4 py-2 space-y-3">
                  {actionPrs.length > 0 && (
                    <div className="border border-[var(--hairline)] rounded-sm bg-[var(--surface)] overflow-hidden">
                      <div className="px-3 py-1.5 bg-[var(--surface-subtle)] border-b border-[var(--hairline)] flex items-center justify-between text-[10.5px] font-mono">
                        <span className="flex items-center gap-1.5 font-semibold text-[var(--signal-red)]">
                          <AlertTriangle className="w-3 h-3" />
                          <span>Action Required</span>
                          <span className="text-[var(--ink-muted)] font-normal">
                            {actionPrs.length}
                          </span>
                        </span>
                        <span className="text-[10px] text-[var(--ink-muted)]">
                          SEVERITY / TAG
                        </span>
                      </div>
                      <div className="divide-y divide-[var(--hairline)]">
                        {actionPrs.map((pr) => {
                          const isSelected = pr.id === selectedPr.id;
                          return (
                            <button
                              key={pr.id}
                              type="button"
                              onClick={() => setSelectedPrId(pr.id)}
                              className={`w-full px-3 py-2 flex items-center justify-between gap-3 text-left transition-colors cursor-pointer ${
                                isSelected
                                  ? "bg-[var(--surface-subtle)]"
                                  : "hover:bg-[var(--canvas)]"
                              }`}
                            >
                              <div className="flex items-center gap-2.5 min-w-0">
                                <span className="w-2 h-2 rounded-full bg-[var(--signal-red)] flex-shrink-0" />
                                <span className="text-[11px] font-mono text-[var(--ink-muted)] flex-shrink-0 tabular-nums">
                                  PR-{pr.number}
                                </span>
                                <span className="text-xs font-medium text-[var(--ink-primary)] truncate">
                                  {pr.title}
                                </span>
                              </div>
                              <div className="flex items-center gap-2 flex-shrink-0 text-[10px] font-mono">
                                <span className="hidden sm:inline px-1.5 py-0.5 rounded-xs border border-[var(--signal-red-border)] bg-[var(--signal-red-bg)] text-[var(--signal-red)] font-semibold">
                                  {pr.severity}
                                </span>
                                <span className="px-1.5 py-0.5 rounded-xs border border-[var(--hairline)] bg-[var(--canvas)] text-[var(--ink-secondary)]">
                                  {pr.tag}
                                </span>
                                <span className="text-[var(--ink-muted)] w-12 text-right tabular-nums">
                                  {pr.timeAgo}
                                </span>
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {passedPrs.length > 0 && (
                    <div className="border border-[var(--hairline)] rounded-sm bg-[var(--surface)] overflow-hidden">
                      <div className="px-3 py-1.5 bg-[var(--surface-subtle)] border-b border-[var(--hairline)] flex items-center justify-between text-[10.5px] font-mono">
                        <span className="flex items-center gap-1.5 font-semibold text-[var(--ink-primary)]">
                          <CheckCircle2 className="w-3 h-3" />
                          <span>Passed Verification</span>
                          <span className="text-[var(--ink-muted)] font-normal">
                            {passedPrs.length}
                          </span>
                        </span>
                        <span className="text-[10px] text-[var(--ink-muted)]">
                          VERDICT
                        </span>
                      </div>
                      <div className="divide-y divide-[var(--hairline)]">
                        {passedPrs.map((pr) => {
                          const isSelected = pr.id === selectedPr.id;
                          return (
                            <button
                              key={pr.id}
                              type="button"
                              onClick={() => setSelectedPrId(pr.id)}
                              className={`w-full px-3 py-2 flex items-center justify-between gap-3 text-left transition-colors cursor-pointer ${
                                isSelected
                                  ? "bg-[var(--surface-subtle)]"
                                  : "hover:bg-[var(--canvas)]"
                              }`}
                            >
                              <div className="flex items-center gap-2.5 min-w-0">
                                <span className="w-2 h-2 rounded-full bg-[var(--ink-primary)] flex-shrink-0" />
                                <span className="text-[11px] font-mono text-[var(--ink-muted)] flex-shrink-0 tabular-nums">
                                  PR-{pr.number}
                                </span>
                                <span className="text-xs font-medium text-[var(--ink-primary)] truncate">
                                  {pr.title}
                                </span>
                              </div>
                              <div className="flex items-center gap-2 flex-shrink-0 text-[10px] font-mono">
                                <span className="px-1.5 py-0.5 rounded-xs border border-[var(--hairline)] bg-[var(--canvas)] text-[var(--ink-primary)]">
                                  APPROVED
                                </span>
                                <span className="text-[var(--ink-muted)] w-12 text-right tabular-nums">
                                  {pr.timeAgo}
                                </span>
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-1 xl:grid-cols-2 gap-3 pt-1 pb-2">
                    <div className="border border-[var(--hairline)] bg-[var(--surface)] rounded-sm flex flex-col justify-between overflow-hidden">
                      <div>
                        <div className="px-3 py-2 border-b border-[var(--hairline)] flex items-center justify-between bg-[var(--surface-subtle)]">
                          <div className="flex items-center gap-1.5 min-w-0">
                            <Terminal className="w-3 h-3 text-[var(--ink-secondary)] flex-shrink-0" />
                            <span className="text-[9.5px] font-mono font-semibold tracking-wider text-[var(--ink-primary)] uppercase truncate">
                              Last Security Advisory &bull; Audit Trail
                            </span>
                          </div>
                          <span
                            className={`text-[9.5px] font-mono font-semibold flex-shrink-0 ${
                              selectedPr.verdict === "REQUEST_CHANGES"
                                ? "text-[var(--signal-red)]"
                                : "text-[var(--ink-secondary)]"
                            }`}
                          >
                            {selectedPr.verdict === "REQUEST_CHANGES"
                              ? "VERIFIER_REJECT"
                              : "POLICY_APPROVED"}
                          </span>
                        </div>

                        <div className="p-2.5 font-mono text-[10px] leading-relaxed space-y-1 bg-[var(--canvas)] text-[var(--ink-secondary)] border-b border-[var(--hairline)]">
                          <div className="text-[var(--ink-muted)] truncate">
                            [2026-12-12T15:27:35Z] [worker] job_id: arq:review:
                            {selectedPr.id}
                          </div>
                          <div className="truncate">
                            [2026-12-12T15:27:35Z] [target] {selectedPr.repo}{" "}
                            &bull; PR #{selectedPr.number} (@{selectedPr.author}
                            )
                          </div>
                          <div className="truncate">
                            [ast_engine] Tree-sitter AST &amp; Diff parser
                            analyzed commit 7a8b9c0
                          </div>
                          {selectedPr.verdict === "REQUEST_CHANGES" ? (
                            <div className="text-[var(--signal-red)] font-medium bg-[var(--signal-red-bg)] px-1.5 py-0.5 rounded-xs border-l-2 border-[var(--signal-red)] truncate">
                              [{selectedPr.severity}] CODE_SECURITY: (
                              {selectedPr.file})
                            </div>
                          ) : (
                            <div className="text-[var(--ink-primary)] px-1.5 py-0.5 rounded-xs border-l-2 border-[var(--ink-primary)] bg-[var(--surface-subtle)] truncate">
                              [policy_gate] Zero violations detected across diff
                              hunks
                            </div>
                          )}
                          <div className="text-[var(--ink-primary)] pt-0.5 truncate">
                            [2026-12-12T15:28:35Z] [publisher] GitHub verdict:{" "}
                            {selectedPr.verdict} (
                            {(selectedPr.executionMs / 1000).toFixed(2)}s)
                          </div>
                        </div>
                      </div>

                      <div className="px-3 py-1.5 text-[9.5px] font-mono text-[var(--ink-muted)] flex items-center justify-between bg-[var(--surface)]">
                        <span className="truncate max-w-[60%]">
                          Target: {selectedPr.file}
                        </span>
                        <span className="tabular-nums">
                          Verified Findings:{" "}
                          {selectedPr.verdict === "REQUEST_CHANGES"
                            ? "1 / 1"
                            : "0 / 0"}
                        </span>
                      </div>
                    </div>

                    <div className="border border-[var(--hairline)] bg-[var(--surface)] rounded-sm flex flex-col justify-between overflow-hidden">
                      <div>
                        <div className="px-3 py-2 border-b border-[var(--hairline)] flex items-center justify-between bg-[var(--surface-subtle)]">
                          <div className="flex items-center gap-1.5 min-w-0">
                            <BarChart2 className="w-3 h-3 text-[var(--ink-secondary)] flex-shrink-0" />
                            <span className="text-[9.5px] font-mono font-semibold tracking-wider text-[var(--ink-primary)] uppercase truncate">
                              Reviews Stream &bull; Last 14 Days
                            </span>
                          </div>
                          <span className="text-[9.5px] font-mono text-[var(--ink-secondary)] flex-shrink-0 tabular-nums">
                            Total {MOCK_PRS.length} Scans
                          </span>
                        </div>

                        <div className="p-3 bg-[var(--canvas)] border-b border-[var(--hairline)]">
                          <div className="h-24 flex items-end justify-between gap-1 pt-4 pb-1">
                            {[
                              { day: "S", count: 0, fail: false },
                              { day: "M", count: 0, fail: false },
                              { day: "T", count: 0, fail: false },
                              { day: "W", count: 0, fail: false },
                              { day: "T", count: 0, fail: false },
                              { day: "F", count: 0, fail: false },
                              { day: "S", count: 0, fail: false },
                              { day: "S", count: 0, fail: false },
                              { day: "M", count: 0, fail: false },
                              { day: "T", count: 0, fail: false },
                              { day: "W", count: 0, fail: false },
                              { day: "T", count: 0, fail: false },
                              { day: "F", count: 2, fail: false },
                              { day: "S", count: 2, fail: true },
                            ].map((bar, idx) => {
                              const heightPct =
                                bar.count === 0 ? 0 : bar.fail ? 88 : 46;
                              return (
                                <div
                                  key={idx}
                                  className="flex-1 flex flex-col items-center gap-1 group relative h-full justify-end"
                                >
                                  <div
                                    className={`w-full rounded-xs transition-all ${
                                      bar.count === 0
                                        ? "bg-[var(--hairline-strong)] h-[2px]"
                                        : bar.fail
                                          ? "bg-[var(--signal-red)]"
                                          : "bg-[var(--ink-primary)]"
                                    }`}
                                    style={{
                                      height:
                                        bar.count === 0
                                          ? "2px"
                                          : `${heightPct}%`,
                                    }}
                                  />
                                  <span className="text-[8.5px] font-mono text-[var(--ink-muted)]">
                                    {bar.day}
                                  </span>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      </div>

                      <div className="px-3 py-1.5 text-[9.5px] font-mono text-[var(--ink-muted)] flex items-center justify-between bg-[var(--surface)]">
                        <div className="flex items-center gap-3">
                          <span className="flex items-center gap-1">
                            <span className="w-2 h-2 rounded-xs bg-[var(--ink-primary)]" />
                            <span>Approved (2)</span>
                          </span>
                          <span className="flex items-center gap-1">
                            <span className="w-2 h-2 rounded-xs bg-[var(--signal-red)]" />
                            <span>Req Changes (2)</span>
                          </span>
                        </div>
                        <span className="tabular-nums">Mean: 0.3/day</span>
                      </div>
                    </div>
                  </div>
                </div>
              </>
            )}

            {navSection === "repos" && (
              <div className="p-4 space-y-3">
                <div className="flex items-center justify-between border-b border-[var(--hairline)] pb-2.5">
                  <div>
                    <h3 className="text-xs font-semibold text-[var(--ink-primary)]">
                      Connected GitHub Repositories
                    </h3>
                    <p className="text-[11px] font-mono text-[var(--ink-muted)]">
                      Synced via GitHub App Installation #184588589
                    </p>
                  </div>
                  <span className="px-2 py-0.5 text-[10px] font-mono border border-[var(--hairline)] bg-[var(--surface)] rounded-xs">
                    AUTO-SYNC ON
                  </span>
                </div>
                <div className="divide-y divide-[var(--hairline)] border border-[var(--hairline)] rounded-sm bg-[var(--surface)]">
                  {MOCK_REPOS.map((repo) => (
                    <div
                      key={repo.name}
                      className="p-3 flex items-center justify-between gap-4"
                    >
                      <div>
                        <div className="text-xs font-mono font-semibold text-[var(--ink-primary)]">
                          {repo.name}
                        </div>
                        <div className="text-[10.5px] font-mono text-[var(--ink-muted)] mt-0.5">
                          {repo.lang} &bull; {repo.scans} PR audits completed
                        </div>
                      </div>
                      <div className="flex items-center gap-2 text-[10px] font-mono">
                        <span className="px-1.5 py-0.5 border border-[var(--hairline)] bg-[var(--canvas)] rounded-xs">
                          {repo.policy}
                        </span>
                        <span className="px-1.5 py-0.5 bg-[var(--ink-primary)] text-[var(--canvas)] rounded-xs">
                          {repo.status}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {navSection === "policies" && (
              <div className="p-4 space-y-3">
                <div className="border-b border-[var(--hairline)] pb-2.5">
                  <h3 className="text-xs font-semibold text-[var(--ink-primary)]">
                    Repository Security Policy Controls
                  </h3>
                  <p className="text-[11px] font-mono text-[var(--ink-muted)]">
                    Enforced automatically by the LangGraph Verdict Node
                  </p>
                </div>
                <div className="space-y-2.5">
                  <div className="p-3 border border-[var(--hairline)] bg-[var(--surface)] rounded-sm flex items-center justify-between">
                    <div>
                      <div className="text-xs font-medium text-[var(--ink-primary)]">
                        Auto-Request Changes on HIGH / CRITICAL
                      </div>
                      <div className="text-[10.5px] font-mono text-[var(--ink-muted)]">
                        Blocks PR merge when verified security findings exceed
                        threshold
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setPolicyStrict(!policyStrict)}
                      className={`px-2.5 py-1 text-[10px] font-mono rounded-xs border cursor-pointer ${
                        policyStrict
                          ? "bg-[var(--ink-primary)] text-[var(--canvas)] border-[var(--ink-primary)]"
                          : "bg-[var(--canvas)] text-[var(--ink-muted)] border-[var(--hairline)]"
                      }`}
                    >
                      {policyStrict ? "ENABLED" : "DISABLED"}
                    </button>
                  </div>

                  <div className="p-3 border border-[var(--hairline)] bg-[var(--surface)] rounded-sm flex items-center justify-between">
                    <div>
                      <div className="text-xs font-medium text-[var(--ink-primary)]">
                        Block Prohibited Licenses (GPL-3.0, AGPL-3.0)
                      </div>
                      <div className="text-[10.5px] font-mono text-[var(--ink-muted)]">
                        Flags copyleft dependencies in package.json &
                        pyproject.toml
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => setPolicyBlockLicense(!policyBlockLicense)}
                      className={`px-2.5 py-1 text-[10px] font-mono rounded-xs border cursor-pointer ${
                        policyBlockLicense
                          ? "bg-[var(--ink-primary)] text-[var(--canvas)] border-[var(--ink-primary)]"
                          : "bg-[var(--canvas)] text-[var(--ink-muted)] border-[var(--hairline)]"
                      }`}
                    >
                      {policyBlockLicense ? "ENABLED" : "DISABLED"}
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          <aside className="w-72 hidden lg:flex flex-col border-l border-[var(--hairline)] bg-[var(--surface)] flex-shrink-0 overflow-y-auto">
            <div className="p-3.5 border-b border-[var(--hairline)] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-mono text-[var(--ink-muted)]">
                <span>INSPECTOR // PR-{selectedPr.number}</span>
                <span>{selectedPr.timeAgo}</span>
              </div>
              <div className="text-xs font-semibold text-[var(--ink-primary)] leading-snug">
                {selectedPr.findingTitle}
              </div>
            </div>

            {/* Properties Table */}
            <div className="p-3.5 border-b border-[var(--hairline)] space-y-2 text-[11px] font-mono">
              <div className="text-[9.5px] uppercase tracking-wider text-[var(--ink-muted)]">
                Verification Properties
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--ink-muted)]">Verdict</span>
                <span
                  className={
                    selectedPr.verdict === "REQUEST_CHANGES"
                      ? "text-[var(--signal-red)] font-semibold"
                      : "text-[var(--ink-primary)] font-semibold"
                  }
                >
                  {selectedPr.verdict}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--ink-muted)]">File</span>
                <span className="text-[var(--ink-primary)] truncate max-w-[140px]">
                  {selectedPr.file}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--ink-muted)]">Diff Hunk</span>
                <span className="text-[var(--ink-primary)]">
                  {selectedPr.lineRange}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--ink-muted)]">Confidence</span>
                <span className="text-[var(--ink-primary)] tabular-nums">
                  {selectedPr.confidence}
                </span>
              </div>
            </div>

            {/* Verified Remediation Suggestion */}
            <div className="p-3.5 space-y-2.5 flex-1">
              <div className="text-[9.5px] font-mono uppercase tracking-wider text-[var(--ink-muted)]">
                Adversarial Analysis
              </div>
              <p className="text-[11px] text-[var(--ink-secondary)] leading-relaxed">
                {selectedPr.findingSummary}
              </p>

              <div className="space-y-1.5 pt-1">
                <div className="text-[10px] font-mono text-[var(--ink-muted)] flex items-center gap-1">
                  <FileCode2 className="w-3 h-3" />
                  <span>Inline Suggestion Block</span>
                </div>
                <div className="p-2 rounded-xs border border-[var(--hairline)] bg-[var(--canvas)] font-mono text-[10px] space-y-1 overflow-x-auto">
                  {selectedPr.verdict === "REQUEST_CHANGES" && (
                    <div className="text-[var(--signal-red)] bg-[var(--signal-red-bg)] px-1 rounded-xs">
                      - {selectedPr.vulnerableCode}
                    </div>
                  )}
                  <div className="text-[var(--ink-primary)] px-1">
                    + {selectedPr.suggestedCode}
                  </div>
                </div>
              </div>
            </div>
          </aside>
        </div>

        {/* Bottom Subtle Fade Overlay for Depth */}
        <div className="pointer-events-none h-6 bg-gradient-to-t from-[var(--canvas)]/60 to-transparent -mt-6 relative z-10" />
      </div>
    </section>
  );
}
