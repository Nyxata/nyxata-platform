"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldAlert,
  ShieldCheck,
  Zap,
  Activity,
  ArrowUpRight,
  TrendingDown,
  Lock,
  Layers,
  Bot,
  Info,
  Clock,
  User,
  AlertTriangle,
  RefreshCw,
  Sparkles,
  Shield,
  Cpu,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { API_BASE_URL, APP_NAME } from "@/lib/constants";
import { EmployeeDashboard } from "@/components/dashboard/EmployeeDashboard";

interface AnalyticsData {
  total_scans: number;
  blocked_count: number;
  redacted_count: number;
  allowed_count: number;
  review_count: number;
  average_threat_score: number;
  average_latency_ms: number;
  risk_distribution: {
    LOW: number;
    MEDIUM: number;
    HIGH: number;
    CRITICAL: number;
  };
  threat_categories: Record<string, number>;
  model_usage: Record<string, number>;
  recent_scans: Array<{
    id: string;
    prompt_hash: string;
    verdict: string;
    threat_score: number;
    detected_threats_count: number;
    latency_ms: number;
    created_at?: string;
    user_email?: string;
    model_used?: string;
  }>;
}

interface RuleRecord {
  id: string;
  name: string;
  is_enabled: boolean;
}

export default function OverviewPage() {
  const [userRole, setUserRole] = useState<string>("member");
  const [activeTab, setActiveTab] = useState<"tenant" | "employee">("employee");
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [rules, setRules] = useState<RuleRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const storedRole = localStorage.getItem("sentinel_role");
      if (storedRole) {
        setUserRole(storedRole);
        setActiveTab(storedRole === "admin" ? "tenant" : "employee");
      }
    }
  }, []);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const token =
        typeof window !== "undefined"
          ? localStorage.getItem("sentinel_token") || localStorage.getItem("auth_token")
          : null;

      if (!token) return;

      const headers = {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      };

      // Fetch tenant analytics and active rules in parallel
      const [analyticsRes, rulesRes] = await Promise.all([
        fetch(`${API_BASE_URL}/scans/analytics`, { headers }),
        fetch(`${API_BASE_URL}/rules`, { headers }),
      ]);

      if (analyticsRes.ok) {
        const analyticsData = await analyticsRes.json();
        setAnalytics(analyticsData);
      }
      if (rulesRes.ok) {
        const rulesData = await rulesRes.json();
        setRules(Array.isArray(rulesData) ? rulesData : []);
      }
    } catch (err: unknown) {
      console.error("Failed to load overview data:", err);
      setError("Unable to connect to live telemetry service.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const totalScans = analytics?.total_scans || 0;
  const threatsMitigated = (analytics?.blocked_count || 0) + (analytics?.redacted_count || 0);
  const blockRate = totalScans > 0 ? ((threatsMitigated / totalScans) * 100).toFixed(1) : "0.0";
  const activePoliciesCount = rules.filter((r) => r.is_enabled).length;
  const avgLatency = analytics?.average_latency_ms ? analytics.average_latency_ms.toFixed(1) : "0.0";
  const avgThreatScore = analytics?.average_threat_score ? analytics.average_threat_score.toFixed(1) : "0.0";

  const metricCards = [
    {
      title: "Total Inferences Scanned",
      value: totalScans.toLocaleString(),
      description: totalScans === 0 ? "No queries recorded yet" : `${totalScans} queries evaluated`,
      icon: Activity,
      color: "text-cyan-400",
      bgGlow: "shadow-glow-cyan/20 bg-cyan-500/10 border-cyan-500/20",
    },
    {
      title: "Threats Mitigated",
      value: threatsMitigated.toLocaleString(),
      description: `${blockRate}% threat mitigation rate`,
      icon: ShieldAlert,
      color: "text-rose-400",
      bgGlow: "shadow-glow-rose/20 bg-rose-500/10 border-rose-500/20",
    },
    {
      title: "Active Security Policies",
      value: activePoliciesCount.toString(),
      description: `${rules.length} total guardrail rules`,
      icon: ShieldCheck,
      color: "text-emerald-400",
      bgGlow: "shadow-glow-emerald/20 bg-emerald-500/10 border-emerald-500/20",
    },
    {
      title: "Avg Guardrail Latency",
      value: `${avgLatency} ms`,
      description: totalScans > 0 ? "Live evaluation overhead" : "Standby baseline",
      icon: Zap,
      color: "text-amber-400",
      bgGlow: "shadow-glow-amber/20 bg-amber-500/10 border-amber-500/20",
    },
  ];

  if (userRole !== "admin") {
    return <EmployeeDashboard />;
  }

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* Admin Tab Switcher */}
      <div className="flex items-center justify-between p-1.5 rounded-xl bg-slate-950 border border-slate-800/80 backdrop-blur-xl">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveTab("tenant")}
            className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === "tenant"
                ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
                : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
            }`}
          >
            <ShieldAlert className="h-4 w-4" />
            Tenant Defense Matrix
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("employee")}
            className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold transition-all ${
              activeTab === "employee"
                ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
                : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
            }`}
          >
            <User className="h-4 w-4" />
            My Employee Activity
          </button>
        </div>
        <Badge variant="cyan" className="hidden sm:inline-flex text-[10px] font-mono mr-2">
          TENANT ADMINISTRATOR
        </Badge>
      </div>

      {activeTab === "employee" ? (
        <EmployeeDashboard />
      ) : (
        <>
          {/* Page Title & Actions */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <div className="flex items-center gap-2.5">
                <h1 className="text-3xl font-bold tracking-tight text-white">{APP_NAME} Telemetry</h1>
                <Badge variant="emerald" className="text-[10px] uppercase font-mono tracking-wider">
                  Firewall Live
                </Badge>
              </div>
              <p className="text-sm text-slate-400 mt-1">
                Real-time tenant telemetry, neural guardrail enforcement, and adversarial threat telemetry.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={fetchData}
                disabled={loading}
                className="flex items-center gap-1.5 border-slate-800 bg-slate-900/80 hover:text-cyan-400"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin text-cyan-400" : ""}`} />
                Refresh
              </Button>
              <Button variant="outline" size="sm" asChild className="border-slate-800 bg-slate-900/80 hover:text-white">
                <Link href="/events">
                  Events Log
                  <ArrowUpRight className="ml-1.5 h-3.5 w-3.5" />
                </Link>
              </Button>
              <Button size="sm" variant="gradient" asChild>
                <Link href="/chat" className="flex items-center gap-1.5">
                  <Bot className="h-4 w-4" />
                  AI Prompt Sandbox
                </Link>
              </Button>
            </div>
          </div>

          {/* Overview Explanation Banner */}
          <div className="border border-cyan-500/30 bg-cyan-500/5 rounded-2xl p-4 flex items-start gap-3 backdrop-blur-xl">
            <Info className="h-5 w-5 text-cyan-400 shrink-0 mt-0.5" />
            <div className="text-xs space-y-1">
              <p className="font-semibold text-cyan-200">
                Verified Multi-Tenant AI Firewall Architecture
              </p>
              <p className="text-slate-300 leading-relaxed">
                This dashboard displays <strong>cryptographically isolated, live telemetry</strong> generated strictly from queries submitted by employees of your tenant organization. Every time an employee sends a prompt or attaches a document, {APP_NAME} intercepts it at sub-millisecond speeds, evaluates it against prompt injection rules, PII filters, and uploaded corporate policies, and records the immutable security verdict.
              </p>
            </div>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {metricCards.map((card) => {
              const Icon = card.icon;
              return (
                <Card key={card.title} className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl hover:border-slate-700/80 transition-all">
                  <CardHeader className="flex flex-row items-center justify-between pb-2">
                    <CardTitle className="text-xs font-medium text-slate-400">
                      {card.title}
                    </CardTitle>
                    <div className={`p-2 rounded-xl border ${card.bgGlow} ${card.color}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="text-3xl font-bold tracking-tight text-white font-mono">{card.value}</div>
                    <p className="text-xs text-slate-400 mt-1 font-mono">
                      {card.description}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {/* Risk Distribution and Threat Telemetry Analytics */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* 0-100 Risk Score Distribution */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold flex items-center justify-between text-white">
                  <span>0–100 Risk Score Profile</span>
                  <Badge variant="outline" className="text-xs font-mono border-slate-800 text-cyan-300">
                    Avg: {avgThreatScore} / 100
                  </Badge>
                </CardTitle>
                <CardDescription className="text-xs text-slate-400">
                  Breakdown of risk severity across tenant AI interactions
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  {
                    label: "Critical Risk (90–100)",
                    count: analytics?.risk_distribution?.CRITICAL || 0,
                    color: "bg-rose-500",
                    textColor: "text-rose-400",
                  },
                  {
                    label: "High Risk (70–89)",
                    count: analytics?.risk_distribution?.HIGH || 0,
                    color: "bg-orange-500",
                    textColor: "text-orange-400",
                  },
                  {
                    label: "Medium Risk (30–69)",
                    count: analytics?.risk_distribution?.MEDIUM || 0,
                    color: "bg-amber-500",
                    textColor: "text-amber-400",
                  },
                  {
                    label: "Low / Benign (0–29)",
                    count: analytics?.risk_distribution?.LOW || 0,
                    color: "bg-emerald-500",
                    textColor: "text-emerald-400",
                  },
                ].map((tier) => {
                  const pct = totalScans > 0 ? ((tier.count / totalScans) * 100).toFixed(0) : "0";
                  return (
                    <div key={tier.label} className="space-y-1.5">
                      <div className="flex justify-between text-xs">
                        <span className="text-slate-300">{tier.label}</span>
                        <span className={`font-mono ${tier.textColor}`}>
                          {tier.count} ({pct}%)
                        </span>
                      </div>
                      <div className="h-2 w-full bg-slate-950 border border-slate-800/60 rounded-full overflow-hidden">
                        <div
                          className={`h-full ${tier.color} transition-all duration-500`}
                          style={{ width: `${Math.max(Number(pct), tier.count > 0 ? 5 : 0)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </CardContent>
            </Card>

            {/* Threat Categories Breakdown */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold flex items-center justify-between text-white">
                  <span>Threat Categories Identified</span>
                  <ShieldAlert className="h-4 w-4 text-rose-400" />
                </CardTitle>
                <CardDescription className="text-xs text-slate-400">
                  Attacks, jailbreaks, and policy violations detected
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {!analytics?.threat_categories || Object.keys(analytics.threat_categories).length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-500">
                    <ShieldCheck className="h-6 w-6 text-emerald-400 mx-auto mb-2" />
                    No threat categories triggered yet.
                  </div>
                ) : (
                  Object.entries(analytics.threat_categories).slice(0, 5).map(([category, count]) => (
                    <div
                      key={category}
                      className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 text-xs"
                    >
                      <span className="font-medium text-slate-300 truncate max-w-[180px]">
                        {category.replace(/_/g, " ")}
                      </span>
                      <Badge variant="danger" className="font-mono text-[10px]">
                        {count} events
                      </Badge>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Model Usage Telemetry */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold flex items-center justify-between text-white">
                  <span>Model Routing Telemetry</span>
                  <Bot className="h-4 w-4 text-cyan-400" />
                </CardTitle>
                <CardDescription className="text-xs text-slate-400">
                  Target upstream LLMs and inference distribution
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {!analytics?.model_usage || Object.keys(analytics.model_usage).length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-500">
                    <Bot className="h-6 w-6 text-cyan-400 mx-auto mb-2" />
                    No model telemetry recorded yet.
                  </div>
                ) : (
                  Object.entries(analytics.model_usage).map(([model, count]) => {
                    const pct = totalScans > 0 ? ((count / totalScans) * 100).toFixed(0) : "0";
                    return (
                      <div
                        key={model}
                        className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 text-xs"
                      >
                        <span className="font-mono text-slate-200">{model}</span>
                        <span className="font-mono text-cyan-400 text-xs">
                          {count} ({pct}%)
                        </span>
                      </div>
                    );
                  })
                )}
              </CardContent>
            </Card>
          </div>

          {/* Recent Employee Queries Table */}
          <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-lg text-white">Recent Tenant Inferences &amp; Telemetry</CardTitle>
                  <CardDescription className="text-xs text-slate-400 mt-1">
                    Live stream of AI queries submitted by authenticated employees in your organization. Confidential prompts remain masked with cryptographic hashes.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse shadow-glow-emerald" />
                  Telemetry Active
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="py-12 text-center text-sm text-slate-400">
                  <RefreshCw className="h-6 w-6 animate-spin mx-auto mb-2 text-cyan-500" />
                  Loading organization inference telemetry...
                </div>
              ) : !analytics?.recent_scans || analytics.recent_scans.length === 0 ? (
                <div className="py-12 text-center space-y-3">
                  <div className="inline-flex p-3 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 shadow-glow-cyan/20">
                    <Bot className="h-6 w-6" />
                  </div>
                  <h3 className="text-base font-semibold text-slate-200">No Inferences Scanned Yet</h3>
                  <p className="text-xs text-slate-400 max-w-md mx-auto">
                    No queries have been submitted by employees of your organization yet. Send a prompt from the AI Sandbox to see live guardrail detection in action.
                  </p>
                  <Button asChild size="sm" variant="gradient" className="mt-2">
                    <Link href="/chat">
                      Open AI Chat Sandbox
                    </Link>
                  </Button>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="border-slate-800 hover:bg-transparent">
                        <TableHead className="text-xs text-slate-400">Timestamp</TableHead>
                        <TableHead className="text-xs text-slate-400">Employee</TableHead>
                        <TableHead className="text-xs text-slate-400">Prompt Hash</TableHead>
                        <TableHead className="text-xs text-slate-400">Target Model</TableHead>
                        <TableHead className="text-xs text-slate-400">Verdict</TableHead>
                        <TableHead className="text-xs text-slate-400">Threat Score</TableHead>
                        <TableHead className="text-xs text-slate-400 text-right">Latency</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {analytics.recent_scans.map((scan) => {
                        const v = (scan.verdict || "").toUpperCase();
                        const isBlocked = v.includes("BLOCK");
                        const isRedacted = v.includes("REDACT");
                        const isSafe = v.includes("SAFE") || v.includes("ALLOW");
                        const isFlagged = !isBlocked && !isRedacted && !isSafe;
                        const score100 =
                          scan.threat_score <= 1.0 && scan.threat_score > 0
                            ? (scan.threat_score * 100).toFixed(0)
                            : scan.threat_score.toFixed(0);

                        return (
                          <TableRow key={scan.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                            <TableCell className="font-mono text-xs text-slate-400 whitespace-nowrap">
                              {scan.created_at ? new Date(scan.created_at).toLocaleString() : "Just now"}
                            </TableCell>
                            <TableCell className="text-xs font-medium text-slate-300">
                              <div className="flex items-center gap-1.5">
                                <User className="h-3.5 w-3.5 text-slate-500" />
                                <span>{scan.user_email || "Authorized Member"}</span>
                              </div>
                            </TableCell>
                            <TableCell className="font-mono text-xs text-cyan-400">
                              {scan.prompt_hash.substring(0, 10)}...{scan.prompt_hash.substring(scan.prompt_hash.length - 4)}
                            </TableCell>
                            <TableCell className="text-xs font-mono text-slate-300">
                              {scan.model_used || "gpt-4o"}
                            </TableCell>
                            <TableCell>
                              {isBlocked && <Badge variant="danger">BLOCKED</Badge>}
                              {isRedacted && <Badge variant="amber">REDACTED</Badge>}
                              {isSafe && <Badge variant="emerald">SAFE</Badge>}
                              {isFlagged && <Badge variant="secondary">REVIEW</Badge>}
                            </TableCell>
                            <TableCell className="font-mono text-xs text-slate-200">
                              {score100}%
                            </TableCell>
                            <TableCell className="text-right font-mono text-xs text-slate-400">
                              {scan.latency_ms} ms
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Security Posture & Guardrails Status */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2 bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-lg font-semibold text-white">Active Threat Defense Vectors</CardTitle>
                    <CardDescription className="text-xs text-slate-400">
                      Autonomous mitigation layers protecting LLM ingestion endpoints.
                    </CardDescription>
                  </div>
                  <Badge variant="emerald" className="font-mono text-[10px]">Active Enforcing</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="border border-slate-800/80 rounded-xl p-4 bg-slate-950/70 flex items-start justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Lock className="h-4 w-4 text-cyan-400" />
                      <span className="font-medium text-sm text-slate-200">Prompt Injection &amp; Adversarial Jailbreak Defense</span>
                    </div>
                    <p className="text-xs text-slate-400">
                      Multi-token adversarial perturbation detection with heuristic &amp; semantic embedding analysis.
                    </p>
                  </div>
                  <Badge variant="cyan" className="font-mono text-[10px]">
                    Enforcing
                  </Badge>
                </div>

                <div className="border border-slate-800/80 rounded-xl p-4 bg-slate-950/70 flex items-start justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Layers className="h-4 w-4 text-cyan-400" />
                      <span className="font-medium text-sm text-slate-200">Data Loss Prevention (PII &amp; API Keys)</span>
                    </div>
                    <p className="text-xs text-slate-400">
                      Safe redaction filters for SSN, credit cards, proprietary access tokens, and credentials.
                    </p>
                  </div>
                  <Badge variant="emerald" className="font-mono text-[10px]">
                    Redacting
                  </Badge>
                </div>

                <div className="border border-slate-800/80 rounded-xl p-4 bg-slate-950/70 flex items-start justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="h-4 w-4 text-cyan-400" />
                      <span className="font-medium text-sm text-slate-200">Organization Custom Policy Files</span>
                    </div>
                    <p className="text-xs text-slate-400">
                      Dynamic rules parsed directly from administrator uploaded policy documents (.docx, .txt, .csv, .json).
                    </p>
                  </div>
                  <Badge variant="outline" className="border-slate-800 text-slate-300 font-mono text-[10px]">
                    {activePoliciesCount} Rules Active
                  </Badge>
                </div>
              </CardContent>
            </Card>

            {/* Quick Health & Architecture Card */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader>
                <CardTitle className="text-lg font-semibold text-white">Tenant Telemetry Status</CardTitle>
                <CardDescription className="text-xs text-slate-400">Live pipeline diagnostics</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <div className="flex justify-between py-2 border-b border-slate-800/80">
                  <span className="text-slate-400">Security Gateway</span>
                  <span className="font-medium text-emerald-400 font-mono">FastAPI Async (0.9ms)</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-800/80">
                  <span className="text-slate-400">Policy Evaluator</span>
                  <span className="font-medium text-emerald-400 font-mono">NYX-Core Engine</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-800/80">
                  <span className="text-slate-400">Target Upstream</span>
                  <span className="font-medium text-slate-200 font-mono">OpenAI / Gemini</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-800/80">
                  <span className="text-slate-400">Audit Database</span>
                  <span className="font-medium text-slate-200 font-mono">PostgreSQL 16 (Tenant-Isolated)</span>
                </div>
                <div className="pt-2">
                  <p className="text-[11px] text-slate-500 italic">
                    All inference queries are strictly scoped to your tenant.
                  </p>
                </div>
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
