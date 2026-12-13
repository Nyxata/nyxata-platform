"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Lock,
  Calendar,
  RefreshCw,
  Bot,
  Activity,
  Info,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Eye,
  FileText,
  Search,
  Sparkles,
  Zap,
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
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { API_BASE_URL } from "@/lib/constants";
import { EmployeeAnalyticsData, SeverityLevel } from "@/types/security";

type TimePeriodOption = "7d" | "30d" | "90d" | "all";

const PERIOD_LABELS: Record<TimePeriodOption, string> = {
  "7d": "Last 7 Days",
  "30d": "Last 30 Days",
  "90d": "Last 90 Days",
  all: "All Time",
};

export const EmployeeDashboard: React.FC = () => {
  const [data, setData] = useState<EmployeeAnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [timePeriod, setTimePeriod] = useState<TimePeriodOption>("30d");
  const [searchTerm, setSearchTerm] = useState("");
  const [showFormulaDetails, setShowFormulaDetails] = useState(false);

  const fetchAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const token =
        typeof window !== "undefined"
          ? localStorage.getItem("sentinel_token") ||
            localStorage.getItem("auth_token")
          : null;

      if (!token) {
        throw new Error("Authentication token not found. Please log in.");
      }

      const res = await fetch(
        `${API_BASE_URL}/scans/employee/analytics?time_period=${timePeriod}`,
        {
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(
          errJson.detail || `Server returned HTTP status ${res.status}`
        );
      }

      const analyticsJson: EmployeeAnalyticsData = await res.json();
      setData(analyticsJson);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Failed to load employee analytics";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, [timePeriod]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  // Filter recent activity table
  const filteredActivity = (data?.recent_activity || []).filter((item) => {
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    return (
      item.prompt_hash.toLowerCase().includes(term) ||
      item.verdict.toLowerCase().includes(term) ||
      item.max_severity.toLowerCase().includes(term) ||
      item.categories.some((c) => c.toLowerCase().includes(term))
    );
  });

  const getSeverityBadgeVariant = (severity: SeverityLevel | string) => {
    switch (severity.toUpperCase()) {
      case "CRITICAL":
        return "danger";
      case "HIGH":
        return "destructive";
      case "MEDIUM":
        return "warning";
      case "LOW":
      default:
        return "emerald";
    }
  };

  const getVerdictBadgeVariant = (verdict: string) => {
    const v = verdict.toUpperCase();
    if (v.includes("BLOCK")) return "danger";
    if (v.includes("REDACT")) return "amber";
    if (v.includes("SAFE") || v.includes("ALLOW")) return "emerald";
    return "secondary";
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header & Date Filter Toolbar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Employee AI Security Telemetry
            </h1>
            <Badge variant="cyan" className="text-[10px] uppercase font-mono tracking-wider">
              Personal Defense Node
            </Badge>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time inspection metrics, data leak mitigations, and exposure severity for{" "}
            <span className="text-cyan-300 font-mono font-medium">{data?.employee_email || "authenticated personnel"}</span>
          </p>
        </div>

        {/* Date Filter & Refresh Button */}
        <div className="flex items-center gap-2 self-stretch sm:self-auto">
          <div className="inline-flex rounded-xl bg-slate-950 p-1 border border-slate-800/80 text-xs">
            {(["7d", "30d", "90d", "all"] as TimePeriodOption[]).map((period) => (
              <button
                key={period}
                type="button"
                onClick={() => setTimePeriod(period)}
                className={`px-3 py-1.5 rounded-lg font-medium transition-all text-xs ${
                  timePeriod === period
                    ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/60"
                }`}
              >
                {PERIOD_LABELS[period]}
              </button>
            ))}
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={fetchAnalytics}
            disabled={loading}
            className="border-slate-800 bg-slate-900/80 h-8 px-2.5 text-xs text-slate-300 hover:text-cyan-400 hover:border-slate-700"
            title="Refresh Analytics"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin text-cyan-400" : ""}`} />
          </Button>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 flex items-start justify-between gap-3 backdrop-blur-xl">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold">Unable to load security telemetry</p>
              <p className="text-xs text-rose-300 mt-0.5">{error}</p>
            </div>
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={fetchAnalytics}
            className="border-rose-500/40 hover:bg-rose-500/20 text-xs h-7 px-3 text-rose-200"
          >
            Retry
          </Button>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && !data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <Card key={i} className="animate-pulse bg-slate-900/60 border-slate-800/80 h-32 backdrop-blur-xl">
                <CardContent className="p-6">
                  <div className="h-4 bg-slate-800 rounded w-1/2 mb-4" />
                  <div className="h-8 bg-slate-800 rounded w-1/3" />
                </CardContent>
              </Card>
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2 animate-pulse bg-slate-900/60 border-slate-800/80 h-72 backdrop-blur-xl" />
            <Card className="animate-pulse bg-slate-900/60 border-slate-800/80 h-72 backdrop-blur-xl" />
          </div>
        </div>
      )}

      {/* Empty State when no prompts sent */}
      {!loading && data && data.total_prompts === 0 && (
        <Card className="border-slate-800/80 bg-slate-900/50 backdrop-blur-xl text-center py-12 px-6">
          <div className="inline-flex p-4 rounded-2xl bg-cyan-500/10 text-cyan-400 mb-4 border border-cyan-500/20 shadow-glow-cyan/20">
            <Bot className="h-10 w-10" />
          </div>
          <h3 className="text-lg font-semibold text-white">
            No Prompt Activity in {PERIOD_LABELS[timePeriod]}
          </h3>
          <p className="text-sm text-slate-400 max-w-md mx-auto mt-2">
            No AI inference prompts or file evaluations were recorded for your account during this time period.
            Send queries through the AI Sandbox to inspect real-time guardrail interception and see your telemetry here.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Button asChild variant="gradient">
              <Link href="/chat">
                <Bot className="h-4 w-4 mr-2" />
                Launch AI Sandbox
              </Link>
            </Button>
            {timePeriod !== "all" && (
              <Button
                variant="outline"
                onClick={() => setTimePeriod("all")}
                className="border-slate-800 text-slate-300 hover:text-white"
              >
                <Calendar className="h-4 w-4 mr-2" />
                View All Time
              </Button>
            )}
          </div>
        </Card>
      )}

      {/* Main Content when data exists */}
      {data && data.total_prompts > 0 && (
        <>
          {/* Top Metric Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Card 1: Total Prompts */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl hover:border-slate-700/80 transition-all shadow-xl">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs font-medium text-slate-400">
                    Total Inferences Evaluated
                  </CardDescription>
                  <div className="p-2 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 shadow-glow-cyan/20">
                    <Activity className="h-4 w-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-white tracking-tight font-mono">
                  {data.total_prompts.toLocaleString()}
                </div>
                <div className="flex items-center gap-2 mt-2 text-xs text-slate-400 font-mono">
                  <span className="text-emerald-400 font-medium">
                    {data.allowed_prompts} permitted
                  </span>
                  <span>•</span>
                  <span className="text-rose-400 font-medium">
                    {data.blocked_prompts} blocked
                  </span>
                </div>
              </CardContent>
            </Card>

            {/* Card 2: Blocked Prompts */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl hover:border-rose-500/30 transition-all shadow-xl">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs font-medium text-slate-400">
                    Prohibited & Blocked
                  </CardDescription>
                  <div className="p-2 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20 shadow-glow-rose/20">
                    <XCircle className="h-4 w-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-rose-400 tracking-tight font-mono">
                  {data.blocked_prompts.toLocaleString()}
                </div>
                <p className="text-xs text-slate-400 mt-2 font-mono">
                  {data.total_prompts > 0
                    ? `${((data.blocked_prompts / data.total_prompts) * 100).toFixed(1)}% intercepted before provider`
                    : "0.0% interception"}
                </p>
              </CardContent>
            </Card>

            {/* Card 3: Prompts with Restricted Content */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl hover:border-amber-500/30 transition-all shadow-xl">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs font-medium text-slate-400">
                    Restricted Content Triggers
                  </CardDescription>
                  <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20 shadow-glow-amber/20">
                    <AlertTriangle className="h-4 w-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-amber-400 tracking-tight font-mono">
                  {data.prompts_containing_restricted_content.toLocaleString()}
                </div>
                <p className="text-xs text-slate-400 mt-2">
                  {data.redacted_prompts > 0
                    ? `${data.redacted_prompts} safely redacted & delivered`
                    : "Policy or sensitive PII detected"}
                </p>
              </CardContent>
            </Card>

            {/* Card 4: Data Leak Prevention Percentage */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl relative overflow-hidden shadow-xl hover:border-emerald-500/30 transition-all">
              <div
                className={`absolute top-0 left-0 right-0 h-1 ${
                  data.data_leak_prevention_percentage >= 90
                    ? "bg-gradient-to-r from-emerald-500 to-cyan-400"
                    : data.data_leak_prevention_percentage >= 70
                    ? "bg-amber-500"
                    : "bg-rose-500"
                }`}
              />
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs font-medium text-slate-400 flex items-center gap-1.5">
                    Data Leak Prevention Rate
                    <button
                      type="button"
                      onClick={() => setShowFormulaDetails(!showFormulaDetails)}
                      className="text-slate-500 hover:text-cyan-400 transition-colors"
                      title="View formula definition"
                    >
                      <HelpCircle className="h-3.5 w-3.5" />
                    </button>
                  </CardDescription>
                  <div
                    className={`p-2 rounded-xl border ${
                      data.data_leak_prevention_percentage >= 90
                        ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20 shadow-glow-emerald/20"
                        : "bg-amber-500/10 text-amber-400 border-amber-500/20"
                    }`}
                  >
                    <ShieldCheck className="h-4 w-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-emerald-400 tracking-tight font-mono">
                  {data.data_leak_prevention_percentage.toFixed(1)}%
                </div>
                {/* Progress bar */}
                <div className="w-full bg-slate-950 h-1.5 rounded-full mt-3 overflow-hidden border border-slate-800/60">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      data.data_leak_prevention_percentage >= 90
                        ? "bg-gradient-to-r from-emerald-500 to-cyan-400"
                        : data.data_leak_prevention_percentage >= 70
                        ? "bg-amber-500"
                        : "bg-rose-500"
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, data.data_leak_prevention_percentage))}%` }}
                  />
                </div>
                <p className="text-[11px] text-slate-500 mt-2 truncate font-mono" title={data.prevention_percentage_formula}>
                  Mitigations / Restricted Prompts
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Formula & Honest Disclosure Callout */}
          <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-800/80 backdrop-blur-xl text-xs space-y-2">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <span className="flex items-center gap-2 font-semibold text-slate-200">
                <Info className="h-4 w-4 text-cyan-400" />
                Prevention Percentage Metric Formula &amp; Safeguard Boundary
              </span>
              <Badge variant="cyan" className="font-mono text-[10px]">
                {data.prevention_percentage_formula}
              </Badge>
            </div>
            <p className="text-slate-400 leading-relaxed">
              <strong className="text-slate-300">Mathematical Definition: </strong>
              The prevention rate calculates the proportion of detected policy violations or sensitive data matches that were actively intercepted and sanitized (blocked before reaching the AI provider or safely redacted).
              If no restricted content was detected, the protection rate is reported as 100.0%.
            </p>
            <p className="text-slate-400 leading-relaxed border-t border-slate-800/80 pt-2 text-[11px]">
              <strong className="text-amber-400 font-medium">Detection Limitation Notice: </strong>
              {data.limitation_disclaimer}
            </p>
          </div>

          {/* Charts Row: Severity Breakdown & Activity Timeline */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Chart 1: Exposure Severity Breakdown */}
            <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-semibold text-white flex items-center justify-between">
                  <span>Exposure Severity Breakdown</span>
                  <Badge variant="outline" className="text-[10px] text-slate-400 border-slate-800 font-mono">
                    Tier Distribution
                  </Badge>
                </CardTitle>
                <CardDescription className="text-xs text-slate-400">
                  Distribution of maximum risk level across evaluated prompts
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Horizontal Stacked Bar */}
                {(() => {
                  const b = data.exposure_severity_breakdown;
                  const total = b.low + b.medium + b.high + b.critical || 1;
                  const pLow = (b.low / total) * 100;
                  const pMed = (b.medium / total) * 100;
                  const pHigh = (b.high / total) * 100;
                  const pCrit = (b.critical / total) * 100;

                  return (
                    <div className="space-y-3">
                      <div className="h-3 w-full rounded-full bg-slate-950 border border-slate-800/80 flex overflow-hidden">
                        {pLow > 0 && (
                          <div
                            style={{ width: `${pLow}%` }}
                            className="bg-emerald-500 transition-all"
                            title={`Low: ${b.low} (${pLow.toFixed(1)}%)`}
                          />
                        )}
                        {pMed > 0 && (
                          <div
                            style={{ width: `${pMed}%` }}
                            className="bg-amber-500 transition-all"
                            title={`Medium: ${b.medium} (${pMed.toFixed(1)}%)`}
                          />
                        )}
                        {pHigh > 0 && (
                          <div
                            style={{ width: `${pHigh}%` }}
                            className="bg-orange-500 transition-all"
                            title={`High: ${b.high} (${pHigh.toFixed(1)}%)`}
                          />
                        )}
                        {pCrit > 0 && (
                          <div
                            style={{ width: `${pCrit}%` }}
                            className="bg-rose-500 transition-all"
                            title={`Critical: ${b.critical} (${pCrit.toFixed(1)}%)`}
                          />
                        )}
                      </div>

                      {/* Tier detail grid */}
                      <div className="grid grid-cols-2 gap-2 pt-1">
                        <div className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 flex items-center justify-between">
                          <span className="flex items-center gap-1.5 text-xs text-emerald-400 font-medium">
                            <span className="h-2 w-2 rounded-full bg-emerald-500 shadow-glow-emerald/50" />
                            Low
                          </span>
                          <span className="text-xs font-bold text-white font-mono">
                            {b.low}{" "}
                            <span className="text-[10px] text-slate-500 font-normal">
                              ({pLow.toFixed(0)}%)
                            </span>
                          </span>
                        </div>
                        <div className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 flex items-center justify-between">
                          <span className="flex items-center gap-1.5 text-xs text-amber-400 font-medium">
                            <span className="h-2 w-2 rounded-full bg-amber-500 shadow-glow-amber/50" />
                            Medium
                          </span>
                          <span className="text-xs font-bold text-white font-mono">
                            {b.medium}{" "}
                            <span className="text-[10px] text-slate-500 font-normal">
                              ({pMed.toFixed(0)}%)
                            </span>
                          </span>
                        </div>
                        <div className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 flex items-center justify-between">
                          <span className="flex items-center gap-1.5 text-xs text-orange-400 font-medium">
                            <span className="h-2 w-2 rounded-full bg-orange-500" />
                            High
                          </span>
                          <span className="text-xs font-bold text-white font-mono">
                            {b.high}{" "}
                            <span className="text-[10px] text-slate-500 font-normal">
                              ({pHigh.toFixed(0)}%)
                            </span>
                          </span>
                        </div>
                        <div className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800/80 flex items-center justify-between">
                          <span className="flex items-center gap-1.5 text-xs text-rose-400 font-medium">
                            <span className="h-2 w-2 rounded-full bg-rose-500 shadow-glow-rose/50" />
                            Critical
                          </span>
                          <span className="text-xs font-bold text-white font-mono">
                            {b.critical}{" "}
                            <span className="text-[10px] text-slate-500 font-normal">
                              ({pCrit.toFixed(0)}%)
                            </span>
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {/* Threat Category Tags */}
                {Object.keys(data.threat_categories || {}).length > 0 && (
                  <div className="pt-3 border-t border-slate-800/80">
                    <p className="text-[11px] font-medium text-slate-400 mb-2">
                      Detected Violation Categories
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {Object.entries(data.threat_categories).map(([cat, count]) => (
                        <Badge
                          key={cat}
                          variant="secondary"
                          className="text-[11px] bg-slate-950 border-slate-800 text-slate-300 font-mono"
                        >
                          {cat}: <strong className="text-cyan-400 ml-1">{count}</strong>
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Chart 2: Daily Activity Timeline */}
            <Card className="lg:col-span-2 bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
              <CardHeader className="pb-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-sm font-semibold text-white">
                      Daily Activity &amp; Guardrail Enforcement Timeline
                    </CardTitle>
                    <CardDescription className="text-xs text-slate-400 mt-0.5">
                      Inference volume and interception trends over {PERIOD_LABELS[timePeriod]}
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-slate-400">
                    <span className="flex items-center gap-1">
                      <span className="h-2.5 w-2.5 rounded-sm bg-cyan-500" /> Allowed
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="h-2.5 w-2.5 rounded-sm bg-rose-500" /> Blocked
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="h-2.5 w-2.5 rounded-sm bg-amber-500" /> Redacted
                    </span>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {data.daily_timeline.length === 0 ? (
                  <div className="h-56 flex items-center justify-center text-xs text-slate-500">
                    No timeline data recorded in this period
                  </div>
                ) : (
                  <div className="space-y-3">
                    {/* Visual Bar Timeline */}
                    <div className="h-52 flex items-end gap-2 pt-6 pb-2 border-b border-slate-800/80 overflow-x-auto">
                      {(() => {
                        const maxVal = Math.max(
                          ...data.daily_timeline.map((d) => d.total_prompts),
                          1
                        );

                        return data.daily_timeline.map((day) => {
                          const heightPct = (day.total_prompts / maxVal) * 100;
                          const blockPct =
                            day.total_prompts > 0
                              ? (day.blocked_prompts / day.total_prompts) * 100
                              : 0;
                          const redactPct =
                            day.total_prompts > 0
                              ? (day.redacted_prompts / day.total_prompts) * 100
                              : 0;
                          const allowPct = Math.max(0, 100 - blockPct - redactPct);

                          return (
                            <div
                              key={day.date}
                              className="flex-1 min-w-[36px] flex flex-col items-center gap-1 group relative"
                            >
                              {/* Hover Tooltip */}
                              <div className="absolute -top-16 opacity-0 group-hover:opacity-100 transition-opacity bg-slate-950 border border-slate-700 text-white rounded-lg p-2 text-[10px] pointer-events-none z-20 whitespace-nowrap shadow-2xl">
                                <p className="font-semibold text-cyan-300 font-mono">{day.date}</p>
                                <p className="text-slate-300 font-mono">
                                  Total: {day.total_prompts} | Blocked: {day.blocked_prompts} | Redacted:{" "}
                                  {day.redacted_prompts}
                                </p>
                              </div>

                              {/* Stacked Bar */}
                              <div
                                className="w-full max-w-[28px] rounded-t overflow-hidden flex flex-col justify-end bg-slate-950/80 border border-slate-800/60"
                                style={{ height: `${Math.max(12, heightPct)}%` }}
                              >
                                {blockPct > 0 && (
                                  <div
                                    style={{ height: `${blockPct}%` }}
                                    className="bg-rose-500 w-full"
                                  />
                                )}
                                {redactPct > 0 && (
                                  <div
                                    style={{ height: `${redactPct}%` }}
                                    className="bg-amber-500 w-full"
                                  />
                                )}
                                {allowPct > 0 && (
                                  <div
                                    style={{ height: `${allowPct}%` }}
                                    className="bg-gradient-to-t from-cyan-600 to-blue-500 w-full"
                                  />
                                )}
                              </div>

                              {/* Day Label */}
                              <span className="text-[10px] text-slate-500 truncate max-w-[42px] font-mono">
                                {day.date.slice(5)}
                              </span>
                            </div>
                          );
                        });
                      })()}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Recent Evaluated Prompts Table */}
          <Card className="bg-slate-900/60 border-slate-800/80 backdrop-blur-xl shadow-xl">
            <CardHeader className="pb-3">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
                <div>
                  <CardTitle className="text-sm font-semibold text-white">
                    Recent Evaluated Prompts &amp; Security Findings
                  </CardTitle>
                  <CardDescription className="text-xs text-slate-400 mt-0.5">
                    Immutable scan ledger with zero raw confidential prompt exposure (SHA-256 masked)
                  </CardDescription>
                </div>
                <div className="relative w-full sm:w-64">
                  <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-slate-500" />
                  <Input
                    placeholder="Search verdict, severity, hash..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-8 text-xs h-8 bg-slate-950/80 border-slate-800 text-white focus-visible:ring-cyan-500/50"
                  />
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {filteredActivity.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-500">
                  {searchTerm
                    ? "No prompt records matching your search query."
                    : "No recent security scan events recorded."}
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="border-slate-800 hover:bg-transparent">
                        <TableHead className="text-xs text-slate-400">Timestamp</TableHead>
                        <TableHead className="text-xs text-slate-400">Prompt Hash</TableHead>
                        <TableHead className="text-xs text-slate-400">Verdict</TableHead>
                        <TableHead className="text-xs text-slate-400">Severity</TableHead>
                        <TableHead className="text-xs text-slate-400">Risk Score</TableHead>
                        <TableHead className="text-xs text-slate-400">Categories Detected</TableHead>
                        <TableHead className="text-xs text-slate-400 text-right">Latency</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {filteredActivity.map((scan) => (
                        <TableRow key={scan.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                          <TableCell className="text-xs text-slate-300 font-mono">
                            {scan.created_at
                              ? new Date(scan.created_at).toLocaleString(undefined, {
                                  month: "short",
                                  day: "numeric",
                                  hour: "2-digit",
                                  minute: "2-digit",
                                })
                              : "Recent"}
                          </TableCell>
                          <TableCell className="text-xs font-mono text-slate-400">
                            {scan.prompt_hash ? `${scan.prompt_hash.slice(0, 12)}...` : "—"}
                          </TableCell>
                          <TableCell>
                            <Badge variant={getVerdictBadgeVariant(scan.verdict)} className="text-[10px] px-2 py-0.5">
                              {scan.verdict}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <Badge variant={getSeverityBadgeVariant(scan.max_severity)} className="text-[10px] px-2 py-0.5">
                              {scan.max_severity}
                            </Badge>
                          </TableCell>
                          <TableCell className="text-xs font-semibold text-slate-200 font-mono">
                            {scan.threat_score.toFixed(0)}/100
                          </TableCell>
                          <TableCell className="text-xs text-slate-400">
                            {scan.categories && scan.categories.length > 0 ? (
                              <div className="flex flex-wrap gap-1">
                                {scan.categories.map((c) => (
                                  <span
                                    key={c}
                                    className="text-[10px] px-1.5 py-0.5 rounded bg-slate-950 text-slate-300 border border-slate-800 font-mono"
                                  >
                                    {c}
                                  </span>
                                ))}
                              </div>
                            ) : (
                              <span className="text-slate-600 text-xs">—</span>
                            )}
                          </TableCell>
                          <TableCell className="text-xs text-slate-400 text-right font-mono">
                            {scan.latency_ms}ms
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};
