"use client";

import React, { useState, useEffect } from "react";
import {
  FileText,
  Upload,
  ShieldCheck,
  AlertCircle,
  CheckCircle2,
  History,
  FileSpreadsheet,
  FileCode,
  Layers,
  Check,
  X,
  Users,
  Key,
  Sparkles,
  RefreshCw,
  Search,
  Filter,
  Plus,
  ShieldAlert,
  Sliders,
  ChevronRight,
  Shield,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { API_BASE_URL, APP_NAME } from "@/lib/constants";

interface ProposedRuleItem {
  id: string;
  name: string;
  rule_type: string;
  action: "ALLOW" | "REDACT" | "BLOCK";
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  threshold: number;
  restricted_patterns: string[];
  sensitive_fields: string[];
  description?: string;
  source_clause?: string;
  status: "PENDING_REVIEW" | "APPROVED" | "REJECTED";
  is_enabled: boolean;
}

interface PolicyVersionItem {
  id: string;
  version_number: number;
  name: string;
  source_filename: string;
  source_type: string;
  status: "PENDING_REVIEW" | "APPROVED" | "ACTIVATED" | "REJECTED" | "SUPERSEDED";
  total_rules: number;
  approved_rules: number;
  rejected_rules: number;
  activated_rules_count: number;
  created_at: string;
  activated_at?: string;
}

interface AuditLogItem {
  id: string;
  event_type: string;
  actor_id?: string;
  description: string;
  created_at: string;
  payload: any;
}

interface ActiveRuleItem {
  id: string;
  name: string;
  rule_type: string;
  action: string;
  severity: string;
  threshold: number;
  is_enabled: boolean;
  configuration?: any;
}

export default function PoliciesPage() {
  const [activeTab, setActiveTab] = useState<"review" | "active" | "versions" | "audit" | "roster">("review");

  // Ingestion & Proposal State
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const [extractError, setExtractError] = useState<string | null>(null);
  const [extractSuccess, setExtractSuccess] = useState<string | null>(null);

  // Active Review Proposal State
  const [currentVersion, setCurrentVersion] = useState<any | null>(null);
  const [proposedRules, setProposedRules] = useState<ProposedRuleItem[]>([]);
  const [isActivating, setIsActivating] = useState(false);
  const [activationMessage, setActivationMessage] = useState<string | null>(null);

  // Versions and Audit Logs
  const [versions, setVersions] = useState<PolicyVersionItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [activeRules, setActiveRules] = useState<ActiveRuleItem[]>([]);
  const [isLoadingData, setIsLoadingData] = useState(false);

  // Personnel Import State
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importingEmployees, setImportingEmployees] = useState(false);
  const [importSummary, setImportSummary] = useState<any | null>(null);
  const [importError, setImportError] = useState<string | null>(null);

  // Load Data
  const loadActiveRules = async () => {
    try {
      const token = localStorage.getItem("sentinel_token");
      if (!token) return;
      const res = await fetch(`${API_BASE_URL}/rules`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setActiveRules(data);
      }
    } catch (e) {
      console.error("Failed to load active rules:", e);
    }
  };

  const loadVersions = async () => {
    try {
      const token = localStorage.getItem("sentinel_token");
      if (!token) return;
      const res = await fetch(`${API_BASE_URL}/policies/versions`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setVersions(data);
      }
    } catch (e) {
      console.error("Failed to load versions:", e);
    }
  };

  const loadAuditLogs = async () => {
    try {
      const token = localStorage.getItem("sentinel_token");
      if (!token) return;
      const res = await fetch(`${API_BASE_URL}/policies/audit-logs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setAuditLogs(data);
      }
    } catch (e) {
      console.error("Failed to load audit logs:", e);
    }
  };

  useEffect(() => {
    loadActiveRules();
    loadVersions();
    loadAuditLogs();
  }, []);

  // Upload and Extract Proposed Rules
  const handleExtractProposedRules = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setIsExtracting(true);
    setExtractError(null);
    setExtractSuccess(null);
    setActivationMessage(null);

    const token = localStorage.getItem("sentinel_token");
    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const res = await fetch(`${API_BASE_URL}/policies/extract-and-propose`, {
        method: "POST",
        headers: {
          Authorization: token ? `Bearer ${token}` : "",
        },
        body: formData,
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to extract policy rules.");
      }

      setCurrentVersion(data);
      setProposedRules(data.proposed_rules || []);
      setExtractSuccess(
        `Successfully extracted ${data.proposed_rules?.length || 0} candidate rules from '${selectedFile.name}'! Review and modify below before explicit activation.`
      );
      setSelectedFile(null);
      await loadVersions();
      await loadAuditLogs();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to process policy file.";
      setExtractError(msg);
    } finally {
      setIsExtracting(false);
    }
  };

  // Inspect existing version
  const handleInspectVersion = async (versionId: string) => {
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/policies/versions/${versionId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setCurrentVersion(data);
        setProposedRules(data.proposed_rules || []);
        setActiveTab("review");
        setExtractSuccess(`Viewing Policy Version #${data.version_number} (${data.name})`);
      }
    } catch (e) {
      console.error("Failed to fetch version details:", e);
    }
  };

  // Modify proposed rule
  const handleUpdateProposedRule = async (
    ruleId: string,
    field: string,
    value: any
  ) => {
    if (!currentVersion) return;
    const token = localStorage.getItem("sentinel_token");

    // Optimistic UI update
    setProposedRules((prev) =>
      prev.map((r) => (r.id === ruleId ? { ...r, [field]: value } : r))
    );

    try {
      const res = await fetch(
        `${API_BASE_URL}/policies/versions/${currentVersion.id}/proposed-rules/${ruleId}`,
        {
          method: "PATCH",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ [field]: value }),
        }
      );
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Failed to update rule.");
      }
      const data = await res.json();
      setCurrentVersion(data);
      setProposedRules(data.proposed_rules || []);
      await loadAuditLogs();
    } catch (err: unknown) {
      console.error("Rule update error:", err);
    }
  };

  // Explicit Activation of Version
  const handleActivateVersion = async () => {
    if (!currentVersion) return;

    setIsActivating(true);
    setActivationMessage(null);
    const token = localStorage.getItem("sentinel_token");

    try {
      const res = await fetch(
        `${API_BASE_URL}/policies/versions/${currentVersion.id}/activate`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
        }
      );

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to activate policy version.");
      }

      setActivationMessage(
        `Explicit Approval Granted: Policy Version #${data.version_number} is now LIVE! Deployed ${data.activated_rules_count} security rules to active enforcement.`
      );
      await loadActiveRules();
      await loadVersions();
      await loadAuditLogs();
      await handleInspectVersion(currentVersion.id);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to activate policy version.";
      setExtractError(msg);
    } finally {
      setIsActivating(false);
    }
  };

  // Reject Version
  const handleRejectVersion = async () => {
    if (!currentVersion) return;
    const token = localStorage.getItem("sentinel_token");

    try {
      const res = await fetch(
        `${API_BASE_URL}/policies/versions/${currentVersion.id}/reject`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      const data = await res.json();
      setCurrentVersion(data);
      setProposedRules(data.proposed_rules || []);
      setExtractSuccess(`Policy Version #${data.version_number} was rejected.`);
      await loadVersions();
      await loadAuditLogs();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to reject policy version.";
      setExtractError(msg);
    }
  };

  // Employee Import Handler
  const handleImportEmployees = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;

    setImportingEmployees(true);
    setImportSummary(null);
    setImportError(null);

    const token = localStorage.getItem("sentinel_token");
    const formData = new FormData();
    formData.append("file", importFile);

    try {
      const res = await fetch(`${API_BASE_URL}/auth/admin/import-employees`, {
        method: "POST",
        headers: {
          Authorization: token ? `Bearer ${token}` : "",
        },
        body: formData,
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to import employee roster.");
      }
      setImportSummary(data);
      setImportFile(null);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to parse employee roster file.";
      setImportError(msg);
    } finally {
      setImportingEmployees(false);
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-20">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <Layers className="h-7 w-7 text-cyan-400" />
              <span>Guardrail &amp; Policy Matrix</span>
            </h1>
            <Badge variant="cyan" className="font-mono text-[10px]">
              NYX-POLICIES
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Ingest structured rules (CSV/JSON) and governance documents (PDF/DOCX), review candidate guardrails, and explicitly authorize live firewall policies.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="emerald" className="font-mono text-xs">
            {activeRules.length} Enforcing Rules
          </Badge>
          <Badge variant="violet" className="font-mono text-xs">
            {versions.length} Versions Tracked
          </Badge>
        </div>
      </div>

      {/* Modern Pill Navigation Tabs */}
      <div className="flex items-center gap-1.5 p-1.5 rounded-2xl bg-slate-950 border border-slate-800/80 backdrop-blur-xl overflow-x-auto">
        <button
          onClick={() => setActiveTab("review")}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
            activeTab === "review"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          Rule Ingestion &amp; Review
        </button>
        <button
          onClick={() => setActiveTab("active")}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
            activeTab === "active"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          Active Guardrails ({activeRules.length})
        </button>
        <button
          onClick={() => setActiveTab("versions")}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
            activeTab === "versions"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          Version History ({versions.length})
        </button>
        <button
          onClick={() => setActiveTab("audit")}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
            activeTab === "audit"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          Audit Ledger ({auditLogs.length})
        </button>
        <button
          onClick={() => setActiveTab("roster")}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
            activeTab === "roster"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          Personnel Roster
        </button>
      </div>

      {/* Tab 1: Rule Ingestion & Proposal Review */}
      {activeTab === "review" && (
        <div className="space-y-6">
          {/* Upload Zone */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Upload className="h-5 w-5 text-cyan-400" />
                <CardTitle className="text-lg text-white">Ingest Policy Document or Structured Rules</CardTitle>
              </div>
              <CardDescription className="text-slate-400 text-xs mt-0.5">
                Upload governance documentation (<strong>PDF, DOCX, TXT</strong>) or structured rule definitions (<strong>CSV, JSON</strong>). Candidate rules are extracted into a sandbox snapshot for your explicit approval prior to activation.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleExtractProposedRules} className="space-y-4">
                <div className="border-2 border-dashed border-slate-800/90 rounded-2xl p-6 flex flex-col items-center justify-center bg-slate-950/60 hover:bg-slate-950/90 hover:border-cyan-500/40 transition-all">
                  <div className="flex items-center gap-3 mb-2">
                    <FileText className="h-6 w-6 text-cyan-400" />
                    <FileSpreadsheet className="h-6 w-6 text-emerald-400" />
                    <FileCode className="h-6 w-6 text-purple-400" />
                  </div>
                  <p className="text-sm text-slate-200 font-medium">Select PDF, DOCX, CSV, or JSON policy file</p>
                  <p className="text-xs text-slate-500 mt-1">Structured rules &amp; natural language clauses are analyzed automatically by the parser.</p>
                  <input
                    type="file"
                    accept=".pdf,.docx,.txt,.csv,.json"
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    className="mt-4 text-xs text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-gradient-to-r file:from-cyan-500 file:to-blue-600 file:text-white hover:file:opacity-90 cursor-pointer"
                  />
                  {selectedFile && (
                    <p className="text-xs text-cyan-400 mt-3 font-mono">
                      Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
                    </p>
                  )}
                </div>

                {extractError && (
                  <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
                    <AlertCircle className="h-4 w-4 shrink-0" />
                    <span>{extractError}</span>
                  </div>
                )}
                {extractSuccess && (
                  <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-xs flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 shrink-0" />
                    <span>{extractSuccess}</span>
                  </div>
                )}
                {activationMessage && (
                  <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center gap-2">
                    <ShieldCheck className="h-5 w-5 shrink-0 text-emerald-400" />
                    <span className="font-semibold">{activationMessage}</span>
                  </div>
                )}

                <div className="flex justify-end">
                  <Button
                    type="submit"
                    variant="gradient"
                    disabled={isExtracting || !selectedFile}
                    className="text-xs font-semibold"
                  >
                    <Sparkles className={`h-3.5 w-3.5 mr-1.5 ${isExtracting ? "animate-spin" : ""}`} />
                    {isExtracting ? "Extracting Candidate Rules..." : "Extract Proposed Rules for Review"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {/* Review Panel of Extracted Rules */}
          {proposedRules.length > 0 && (
            <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
              <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-slate-800/80">
                <div>
                  <div className="flex items-center gap-2">
                    <CardTitle className="text-lg text-white">
                      Review Candidate Rules (Version #{currentVersion?.version_number || 1})
                    </CardTitle>
                    <Badge
                      variant={currentVersion?.status === "ACTIVATED" ? "emerald" : "amber"}
                      className="font-mono text-[10px]"
                    >
                      {currentVersion?.status || "PENDING_REVIEW"}
                    </Badge>
                  </div>
                  <CardDescription className="text-slate-400 text-xs mt-1">
                    Source: {currentVersion?.source_filename} &bull; Adjust enforcement actions, patterns, or thresholds. Rules take effect only after explicit authorization.
                  </CardDescription>
                </div>

                <div className="flex items-center gap-2">
                  {currentVersion?.status !== "ACTIVATED" && (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleRejectVersion}
                        className="border-slate-800 hover:bg-slate-800 text-xs text-slate-300 hover:text-rose-400"
                      >
                        <X className="h-3.5 w-3.5 mr-1 text-rose-400" />
                        Reject Proposal
                      </Button>
                      <Button
                        size="sm"
                        onClick={handleActivateVersion}
                        disabled={isActivating}
                        className="bg-emerald-600 hover:bg-emerald-500 text-xs text-white shadow-glow-emerald/20 font-semibold"
                      >
                        <Check className="h-3.5 w-3.5 mr-1.5" />
                        {isActivating ? "Activating Rules..." : "Authorize & Activate Version"}
                      </Button>
                    </>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <div className="space-y-4">
                  {proposedRules.map((rule) => (
                    <div
                      key={rule.id}
                      className={`border rounded-2xl p-4 transition-all ${
                        rule.status === "REJECTED"
                          ? "border-rose-900/40 bg-rose-950/10 opacity-60"
                          : rule.status === "APPROVED"
                          ? "border-emerald-500/30 bg-slate-950/70"
                          : "border-slate-800/80 bg-slate-950/80"
                      }`}
                    >
                      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-semibold text-sm text-slate-100">{rule.name}</span>
                            <Badge variant="outline" className="border-slate-800 text-slate-400 text-[10px] font-mono">
                              {rule.rule_type}
                            </Badge>
                            <Badge
                              variant={
                                rule.severity === "CRITICAL"
                                  ? "danger"
                                  : rule.severity === "HIGH"
                                  ? "destructive"
                                  : "amber"
                              }
                              className="text-[10px] font-mono"
                            >
                              {rule.severity}
                            </Badge>
                          </div>
                          {rule.description && (
                            <p className="text-xs text-slate-400">{rule.description}</p>
                          )}
                          {rule.source_clause && (
                            <p className="text-[11px] text-slate-400 italic mt-1 bg-slate-900/60 p-2 rounded-xl border border-slate-800 font-mono">
                              Clause: &quot;{rule.source_clause}&quot;
                            </p>
                          )}
                        </div>

                        {/* Interactive Controls */}
                        {currentVersion?.status !== "ACTIVATED" && (
                          <div className="flex items-center gap-2 shrink-0">
                            {/* Action selector */}
                            <select
                              value={rule.action}
                              onChange={(e) =>
                                handleUpdateProposedRule(rule.id, "action", e.target.value)
                              }
                              className="bg-slate-900 border border-slate-800 rounded-lg text-xs px-2.5 py-1 text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
                            >
                              <option value="BLOCK">BLOCK</option>
                              <option value="REDACT">REDACT</option>
                              <option value="ALLOW">ALLOW</option>
                            </select>

                            {/* Severity selector */}
                            <select
                              value={rule.severity}
                              onChange={(e) =>
                                handleUpdateProposedRule(rule.id, "severity", e.target.value)
                              }
                              className="bg-slate-900 border border-slate-800 rounded-lg text-xs px-2.5 py-1 text-slate-200 focus:outline-none focus:border-cyan-500 font-mono"
                            >
                              <option value="CRITICAL">CRITICAL</option>
                              <option value="HIGH">HIGH</option>
                              <option value="MEDIUM">MEDIUM</option>
                              <option value="LOW">LOW</option>
                            </select>

                            {/* Approval Toggle */}
                            <Button
                              size="sm"
                              variant={rule.status === "APPROVED" ? "default" : "outline"}
                              className={`h-7 text-xs px-2.5 rounded-lg ${
                                rule.status === "APPROVED"
                                  ? "bg-emerald-600 hover:bg-emerald-500 text-white font-medium shadow-glow-emerald/20"
                                  : "border-slate-800 text-slate-300 hover:text-white"
                              }`}
                              onClick={() =>
                                handleUpdateProposedRule(
                                  rule.id,
                                  "status",
                                  rule.status === "APPROVED" ? "PENDING_REVIEW" : "APPROVED"
                                )
                              }
                            >
                              {rule.status === "APPROVED" ? "Approved" : "Approve"}
                            </Button>

                            <Button
                              size="sm"
                              variant={rule.status === "REJECTED" ? "destructive" : "outline"}
                              className={`h-7 text-xs px-2.5 rounded-lg ${
                                rule.status === "REJECTED"
                                  ? "bg-rose-600 text-white"
                                  : "border-slate-800 text-slate-400 hover:text-rose-400"
                              }`}
                              onClick={() =>
                                handleUpdateProposedRule(
                                  rule.id,
                                  "status",
                                  rule.status === "REJECTED" ? "PENDING_REVIEW" : "REJECTED"
                                )
                              }
                            >
                              {rule.status === "REJECTED" ? "Rejected" : "Reject"}
                            </Button>
                          </div>
                        )}
                      </div>

                      {/* Restricted Patterns & Sensitive Fields Tags */}
                      <div className="mt-3 flex flex-wrap gap-2 pt-2 border-t border-slate-800/60">
                        {rule.restricted_patterns && rule.restricted_patterns.length > 0 && (
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-[11px] text-slate-400 font-medium font-mono">Restricted Patterns:</span>
                            {rule.restricted_patterns.map((p, idx) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 rounded-md text-[10px] bg-rose-500/10 text-rose-300 border border-rose-500/20 font-mono"
                              >
                                {p}
                              </span>
                            ))}
                          </div>
                        )}

                        {rule.sensitive_fields && rule.sensitive_fields.length > 0 && (
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="text-[11px] text-slate-400 font-medium font-mono">Sensitive Fields:</span>
                            {rule.sensitive_fields.map((f, idx) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 rounded-md text-[10px] bg-violet-500/10 text-violet-300 border border-violet-500/20 font-mono"
                              >
                                {f}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Tab 2: Active Guardrails */}
      {activeTab === "active" && (
        <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
          <CardHeader>
            <CardTitle className="text-lg text-white">Live Enforced Security Guardrails</CardTitle>
            <CardDescription className="text-slate-400 text-xs">
              Rules currently evaluated against employee prompts and AI inferences in real-time.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {activeRules.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">
                No active security rules deployed yet. Ingest and activate a policy document above.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="border-slate-800 hover:bg-transparent">
                      <TableHead className="text-xs text-slate-400">Rule Name</TableHead>
                      <TableHead className="text-xs text-slate-400">Type</TableHead>
                      <TableHead className="text-xs text-slate-400">Action</TableHead>
                      <TableHead className="text-xs text-slate-400">Severity</TableHead>
                      <TableHead className="text-xs text-slate-400">Threshold</TableHead>
                      <TableHead className="text-xs text-slate-400">Patterns &amp; Fields</TableHead>
                      <TableHead className="text-xs text-slate-400">Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {activeRules.map((r) => (
                      <TableRow key={r.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                        <TableCell className="font-medium text-xs text-slate-200">{r.name}</TableCell>
                        <TableCell className="text-xs text-slate-400 font-mono">{r.rule_type}</TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              r.action === "BLOCK"
                                ? "danger"
                                : r.action === "REDACT"
                                ? "amber"
                                : "outline"
                            }
                            className="text-[10px] font-mono"
                          >
                            {r.action}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-slate-400 font-mono">{r.severity}</TableCell>
                        <TableCell className="text-xs font-mono text-cyan-400">{r.threshold}</TableCell>
                        <TableCell className="text-xs text-slate-400 max-w-[200px] truncate font-mono">
                          {r.configuration?.blocked_keywords?.join(", ") ||
                            r.configuration?.restricted_patterns?.join(", ") ||
                            r.configuration?.sensitive_categories?.join(", ") ||
                            "Standard Heuristics"}
                        </TableCell>
                        <TableCell>
                          <Badge variant="emerald" className="text-[10px] font-mono">
                            Active
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Tab 3: Policy Version History */}
      {activeTab === "versions" && (
        <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-lg text-white">Policy Document Versions</CardTitle>
                <CardDescription className="text-slate-400 text-xs">
                  Audit trail of all uploaded policy snapshots, candidate versions, and activation lifecycles.
                </CardDescription>
              </div>
              <Button size="sm" variant="outline" onClick={loadVersions} className="border-slate-800 text-xs text-slate-300 hover:text-white">
                <RefreshCw className="h-3.5 w-3.5 mr-1" />
                Refresh
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {versions.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">No policy versions recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="border-slate-800 hover:bg-transparent">
                      <TableHead className="text-xs text-slate-400">Version</TableHead>
                      <TableHead className="text-xs text-slate-400">Policy Name</TableHead>
                      <TableHead className="text-xs text-slate-400">Source File</TableHead>
                      <TableHead className="text-xs text-slate-400">Type</TableHead>
                      <TableHead className="text-xs text-slate-400">Status</TableHead>
                      <TableHead className="text-xs text-slate-400">Rules (Total/Approved)</TableHead>
                      <TableHead className="text-xs text-slate-400">Created At</TableHead>
                      <TableHead className="text-xs text-slate-400">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {versions.map((v) => (
                      <TableRow key={v.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                        <TableCell className="font-mono text-xs text-cyan-400 font-bold">
                          v{v.version_number}
                        </TableCell>
                        <TableCell className="font-medium text-xs text-slate-200">{v.name}</TableCell>
                        <TableCell className="text-xs text-slate-400 font-mono">{v.source_filename}</TableCell>
                        <TableCell className="text-xs uppercase text-slate-400 font-mono">{v.source_type}</TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              v.status === "ACTIVATED"
                                ? "emerald"
                                : v.status === "PENDING_REVIEW"
                                ? "amber"
                                : "outline"
                            }
                            className="text-[10px] font-mono"
                          >
                            {v.status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-slate-400 font-mono">
                          {v.total_rules} rules ({v.approved_rules} approved)
                        </TableCell>
                        <TableCell className="text-xs text-slate-500 font-mono">
                          {new Date(v.created_at).toLocaleDateString()}
                        </TableCell>
                        <TableCell>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => handleInspectVersion(v.id)}
                            className="h-7 text-xs text-cyan-400 hover:text-cyan-300 hover:bg-cyan-500/10 font-mono"
                          >
                            Inspect &amp; Review
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Tab 4: Policy Audit Trail */}
      {activeTab === "audit" && (
        <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-lg text-white">Policy Change Audit Trail</CardTitle>
                <CardDescription className="text-slate-400 text-xs">
                  Immutable compliance audit logs tracking rule proposals, review modifications, and explicit activations.
                </CardDescription>
              </div>
              <Button size="sm" variant="outline" onClick={loadAuditLogs} className="border-slate-800 text-xs text-slate-300 hover:text-white">
                <RefreshCw className="h-3.5 w-3.5 mr-1" />
                Refresh
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {auditLogs.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">No audit trail events recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="border-slate-800 hover:bg-transparent">
                      <TableHead className="text-xs text-slate-400">Timestamp</TableHead>
                      <TableHead className="text-xs text-slate-400">Event</TableHead>
                      <TableHead className="text-xs text-slate-400">Actor</TableHead>
                      <TableHead className="text-xs text-slate-400">Description</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {auditLogs.map((log) => (
                      <TableRow key={log.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                        <TableCell className="text-xs text-slate-400 whitespace-nowrap font-mono">
                          {new Date(log.created_at).toLocaleString()}
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              log.event_type === "POLICY_ACTIVATED"
                                ? "emerald"
                                : log.event_type === "POLICY_REJECTED"
                                ? "danger"
                                : "outline"
                            }
                            className="text-[10px] font-mono"
                          >
                            {log.event_type}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs text-slate-300 font-mono">{log.actor_id || "System"}</TableCell>
                        <TableCell className="text-xs text-slate-300">{log.description}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Tab 5: Employee Personnel Roster Import */}
      {activeTab === "roster" && (
        <div className="space-y-6">
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Users className="h-5 w-5 text-cyan-400" />
                <CardTitle className="text-lg text-white">Import Employee Personnel Roster</CardTitle>
              </div>
              <CardDescription className="text-slate-400 text-xs">
                Upload validated CSV or XLSX roster files containing employee names and work email addresses to provision organization credentials.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleImportEmployees} className="space-y-4">
                <div className="border-2 border-dashed border-slate-800/90 rounded-2xl p-6 flex flex-col items-center justify-center bg-slate-950/60 hover:bg-slate-950/90 hover:border-cyan-500/40 transition-all">
                  <FileSpreadsheet className="h-8 w-8 text-emerald-400 mb-2" />
                  <p className="text-sm text-slate-200 font-medium">Select .csv or .xlsx employee roster</p>
                  <input
                    type="file"
                    accept=".csv,.xlsx"
                    onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                    className="mt-4 text-xs text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-gradient-to-r file:from-cyan-500 file:to-blue-600 file:text-white hover:file:opacity-90 cursor-pointer"
                  />
                  {importFile && (
                    <p className="text-xs text-emerald-400 mt-3 font-mono">
                      Selected: {importFile.name} ({(importFile.size / 1024).toFixed(1)} KB)
                    </p>
                  )}
                </div>

                {importError && (
                  <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
                    <AlertCircle className="h-4 w-4 shrink-0" />
                    <span>{importError}</span>
                  </div>
                )}

                <div className="flex justify-end">
                  <Button
                    type="submit"
                    variant="gradient"
                    disabled={importingEmployees || !importFile}
                    className="text-xs font-semibold"
                  >
                    <Upload className="h-3.5 w-3.5 mr-1.5" />
                    {importingEmployees ? "Processing Roster..." : "Validate & Import Employees"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {importSummary && (
            <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
              <CardHeader>
                <CardTitle className="text-lg text-white">Import Summary</CardTitle>
                <CardDescription className="text-slate-400 text-xs">
                  File: {importSummary.filename} &bull; Total Rows: {importSummary.total_rows}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="p-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10">
                    <div className="text-xs text-emerald-400 font-medium font-mono">Provisioned Accounts</div>
                    <div className="text-2xl font-bold text-white mt-1 font-mono">{importSummary.provisioned_count}</div>
                  </div>
                  <div className="p-4 rounded-xl border border-cyan-500/30 bg-cyan-500/10">
                    <div className="text-xs text-cyan-400 font-medium font-mono">Existing Members</div>
                    <div className="text-2xl font-bold text-white mt-1 font-mono">{importSummary.existing_count}</div>
                  </div>
                  <div className="p-4 rounded-xl border border-rose-500/30 bg-rose-500/10">
                    <div className="text-xs text-rose-400 font-medium font-mono">Invalid / Duplicate Rows</div>
                    <div className="text-2xl font-bold text-white mt-1 font-mono">{importSummary.invalid_count}</div>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 text-xs text-slate-300 font-mono">
                  {importSummary.security_notice}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
