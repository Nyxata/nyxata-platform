"use client";

import React, { useEffect, useState, useRef } from "react";
import {
  Building2,
  Key,
  ShieldCheck,
  ShieldAlert,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Lock,
  Eye,
  EyeOff,
  Cpu,
  Server,
  Zap,
  Users,
  UserPlus,
  Upload,
  FileSpreadsheet,
  Download,
  UserCheck,
  UserX,
  Check,
  AlertTriangle,
  Mail,
  Copy,
  Sparkles,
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

interface OrgData {
  id: string;
  name: string;
  slug: string;
  is_active: boolean;
  ai_provider: string;
  has_master_api_key: boolean;
  masked_api_key: string | null;
  created_at: string;
}

interface EmployeeItem {
  id: string;
  email: string;
  full_name?: string;
  role: string;
  is_active: boolean;
  created_at: string;
  organization_id: string;
}

interface ImportRowResult {
  row_number: number;
  name?: string;
  email?: string;
  status: "provisioned" | "already_member" | "reassigned" | "invalid";
  reason?: string;
  invitation_token?: string;
}

interface ImportSummary {
  filename: string;
  total_rows: number;
  provisioned_count: number;
  existing_count: number;
  invalid_count: number;
  plaintext_password_detected: boolean;
  security_notice: string;
  results: ImportRowResult[];
}

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<"provider" | "employees" | "organization">("provider");

  // Organization State
  const [org, setOrg] = useState<OrgData | null>(null);
  const [isLoadingOrg, setIsLoadingOrg] = useState(true);
  const [editOrgName, setEditOrgName] = useState("");
  const [isUpdatingOrg, setIsUpdatingOrg] = useState(false);
  const [orgFeedback, setOrgFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);

  // AI Provider State
  const [configProvider, setConfigProvider] = useState("openai");
  const [configApiKey, setConfigApiKey] = useState("");
  const [showConfigKey, setShowConfigKey] = useState(false);
  const [isValidatingConfig, setIsValidatingConfig] = useState(false);
  const [isSavingConfig, setIsSavingConfig] = useState(false);
  const [configFeedback, setConfigFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  // Key Rotation State
  const [rotationKey, setRotationKey] = useState("");
  const [rotationProvider, setRotationProvider] = useState("openai");
  const [showRotationKey, setShowRotationKey] = useState(false);
  const [validateBeforeRotation, setValidateBeforeRotation] = useState(true);
  const [isRotating, setIsRotating] = useState(false);
  const [rotationFeedback, setRotationFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  // Employee Management State
  const [employees, setEmployees] = useState<EmployeeItem[]>([]);
  const [isLoadingEmployees, setIsLoadingEmployees] = useState(false);
  const [employeeActionFeedback, setEmployeeActionFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  // Employee Bulk Import State
  const [importFile, setImportFile] = useState<File | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [importSummary, setImportSummary] = useState<ImportSummary | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchOrgDetails = async () => {
    setIsLoadingOrg(true);
    try {
      const token =
        typeof window !== "undefined"
          ? localStorage.getItem("sentinel_token") || localStorage.getItem("auth_token")
          : null;
      if (!token) return;

      const res = await fetch(`${API_BASE_URL}/auth/organization`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setOrg(data);
        setEditOrgName(data.name || "");
        if (data.ai_provider) {
          setConfigProvider(data.ai_provider);
          setRotationProvider(data.ai_provider);
        }
      }
    } catch (e) {
      console.error("Failed to load organization settings:", e);
    } finally {
      setIsLoadingOrg(false);
    }
  };

  const fetchEmployees = async () => {
    setIsLoadingEmployees(true);
    try {
      const token =
        typeof window !== "undefined"
          ? localStorage.getItem("sentinel_token") || localStorage.getItem("auth_token")
          : null;
      if (!token) return;

      const res = await fetch(`${API_BASE_URL}/auth/employees`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setEmployees(Array.isArray(data) ? data : []);
      }
    } catch (e) {
      console.error("Failed to load employees:", e);
    } finally {
      setIsLoadingEmployees(false);
    }
  };

  useEffect(() => {
    fetchOrgDetails();
    fetchEmployees();
  }, []);

  const handleUpdateOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editOrgName.trim()) return;

    setIsUpdatingOrg(true);
    setOrgFeedback(null);
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/auth/organization`, {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name: editOrgName.trim() }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to update organization name.");
      }
      setOrg(data);
      setOrgFeedback({ type: "success", message: "Organization name updated successfully." });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Update failed.";
      setOrgFeedback({ type: "error", message: msg });
    } finally {
      setIsUpdatingOrg(false);
    }
  };

  const handleValidateConnection = async () => {
    if (!configApiKey.trim()) return;

    setIsValidatingConfig(true);
    setConfigFeedback(null);
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/organizations/ai-provider/validate`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ai_provider: configProvider,
          api_key: configApiKey.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok || data.valid === false) {
        throw new Error(data.message || data.detail || "Upstream provider connection check failed.");
      }
      setConfigFeedback({
        type: "success",
        message: `Connection Verified: Successfully authenticated with ${configProvider.toUpperCase()} (${data.message || "Active"}).`,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Validation failed.";
      setConfigFeedback({ type: "error", message: msg });
    } finally {
      setIsValidatingConfig(false);
    }
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!configApiKey.trim()) return;

    setIsSavingConfig(true);
    setConfigFeedback(null);
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/organizations/ai-provider/configure`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ai_provider: configProvider,
          api_key: configApiKey.trim(),
          validate_connection: true,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || data.message || "Failed to save provider configuration.");
      }
      setConfigFeedback({
        type: "success",
        message: `Provider credential securely stored! AES-256-GCM encrypted and active for all authorized tenant employees.`,
      });
      setConfigApiKey("");
      await fetchOrgDetails();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Configuration failed.";
      setConfigFeedback({ type: "error", message: msg });
    } finally {
      setIsSavingConfig(false);
    }
  };

  const handleRotateCredential = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rotationKey.trim()) return;

    setIsRotating(true);
    setRotationFeedback(null);
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/organizations/ai-provider/rotate`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          new_api_key: rotationKey.trim(),
          ai_provider: rotationProvider,
          validate_before_rotation: validateBeforeRotation,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || data.message || "Credential rotation failed.");
      }
      setRotationFeedback({
        type: "success",
        message: `Master credential successfully rotated! Previous ciphertext was purged and updated. Active key: ${data.masked_key}`,
      });
      setRotationKey("");
      await fetchOrgDetails();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Rotation failed.";
      setRotationFeedback({ type: "error", message: msg });
    } finally {
      setIsRotating(false);
    }
  };

  const handleToggleEmployeeStatus = async (employee: EmployeeItem) => {
    setEmployeeActionFeedback(null);
    try {
      const token = localStorage.getItem("sentinel_token");
      const res = await fetch(`${API_BASE_URL}/auth/employees/${employee.id}/toggle-status`, {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to toggle status.");
      }
      setEmployeeActionFeedback({
        type: "success",
        message: `Personnel account for ${employee.email} is now ${data.is_active ? "ACTIVE" : "DEACTIVATED"}.`,
      });
      await fetchEmployees();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Action failed.";
      setEmployeeActionFeedback({ type: "error", message: msg });
    }
  };

  const handleImportEmployees = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) return;

    setIsImporting(true);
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
        throw new Error(data.detail || "Failed to process employee roster.");
      }
      setImportSummary(data);
      setImportFile(null);
      await fetchEmployees();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Import failed.";
      setImportError(msg);
    } finally {
      setIsImporting(false);
    }
  };

  const downloadSampleCSV = () => {
    const csvContent =
      "data:text/csv;charset=utf-8," +
      "name,email\n" +
      "Alice Chen,alice@acme.ai\n" +
      "Bob Martinez,bob@acme.ai\n" +
      "Carol Smith,carol@acme.ai\n";
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", "nyxata-employee-roster-sample.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-16">
      {/* Page Header */}
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
            <Server className="h-7 w-7 text-cyan-400" />
            <span>Tenant &amp; Security Console</span>
          </h1>
          <Badge variant="cyan" className="font-mono text-[10px]">
            VAULT SECURE
          </Badge>
        </div>
        <p className="text-sm text-slate-400 mt-1">
          Configure tenant boundaries, personnel authentication rosters, and upstream AI foundation credentials protected with AES-256-GCM.
        </p>
      </div>

      {/* Modern Navigation Tabs */}
      <div className="flex items-center gap-1.5 p-1.5 rounded-2xl bg-slate-950 border border-slate-800/80 backdrop-blur-xl">
        <button
          onClick={() => setActiveTab("provider")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2 ${
            activeTab === "provider"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          <Cpu className="h-4 w-4" />
          <span>AI Provider &amp; Vault Encryption</span>
        </button>
        <button
          onClick={() => setActiveTab("employees")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2 ${
            activeTab === "employees"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          <Users className="h-4 w-4" />
          <span>Personnel Management</span>
          {employees.length > 0 && (
            <Badge variant="cyan" className="text-[10px] ml-1 px-1.5 py-0 font-mono">
              {employees.length}
            </Badge>
          )}
        </button>
        <button
          onClick={() => setActiveTab("organization")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all flex items-center gap-2 ${
            activeTab === "organization"
              ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
              : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
          }`}
        >
          <Building2 className="h-4 w-4" />
          <span>Tenant Organization Profile</span>
        </button>
      </div>

      {/* ========================================================================= */}
      {/* TAB 1: AI Provider & Encryption */}
      {/* ========================================================================= */}
      {activeTab === "provider" && (
        <div className="space-y-6">
          {/* Active Key Status Card */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Lock className="h-5 w-5 text-cyan-400" />
                  <CardTitle className="text-lg text-white">Active Provider Key Status</CardTitle>
                </div>
                {org?.has_master_api_key ? (
                  <Badge variant="emerald" className="flex items-center gap-1.5 font-mono text-[10px]">
                    <CheckCircle2 className="h-3 w-3" />
                    Encrypted Key Active
                  </Badge>
                ) : (
                  <Badge variant="amber" className="flex items-center gap-1.5 font-mono text-[10px]">
                    <AlertCircle className="h-3 w-3" />
                    No Master Key Configured
                  </Badge>
                )}
              </div>
              <CardDescription className="text-xs text-slate-400">
                Server-side vault storage using authenticated AES-256-GCM. Raw keys are never sent to employee browsers or stored in plaintext.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-xs">
                <div>
                  <span className="text-slate-400 block mb-1">Active AI Provider</span>
                  <span className="font-semibold text-slate-100 capitalize text-sm font-mono">
                    {org?.ai_provider || "OpenAI"}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400 block mb-1">Masked Key Preview</span>
                  <span className="font-mono text-cyan-400 text-xs">
                    {org?.masked_api_key || "None configured"}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400 block mb-1">Encryption Mode</span>
                  <span className="font-mono text-emerald-400 text-xs">AES-256-GCM (Authenticated)</span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Configuration Form Card */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <form onSubmit={handleSaveConfig}>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Key className="h-5 w-5 text-cyan-400" />
                  <CardTitle className="text-lg text-white">Configure Upstream AI Provider Key</CardTitle>
                </div>
                <CardDescription className="text-xs text-slate-400">
                  Select your tenant&apos;s target foundation model provider and supply the master secret API key.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-300">Target AI Provider</label>
                  <select
                    value={configProvider}
                    onChange={(e) => setConfigProvider(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyan-500 font-mono"
                  >
                    <option value="openai">OpenAI (GPT-4o, GPT-4, o1)</option>
                    <option value="gemini">Google Gemini (Gemini 2.5 Flash, 2.5 Pro)</option>
                    <option value="groq">Groq Cloud (Llama 3.3 70B, Llama 3.1 8B)</option>
                  </select>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-slate-300">Master Secret Key</label>
                    {configApiKey.trim() && (
                      <span className="text-[11px] font-mono text-cyan-400">
                        Detected: {
                          configApiKey.trim().startsWith("AQ.") || configApiKey.trim().startsWith("AIza") || configApiKey.trim().startsWith("AQ")
                            ? "Google Gemini"
                            : configApiKey.trim().startsWith("gsk_")
                            ? "Groq Cloud"
                            : configApiKey.trim().startsWith("sk-")
                            ? "OpenAI"
                            : configProvider.toUpperCase()
                        }
                      </span>
                    )}
                  </div>
                  <div className="relative">
                    <Input
                      type={showConfigKey ? "text" : "password"}
                      value={configApiKey}
                      onChange={(e) => {
                        const val = e.target.value;
                        setConfigApiKey(val);
                        const trimmed = val.trim();
                        if (trimmed.startsWith("AQ.") || trimmed.startsWith("AIza") || trimmed.startsWith("AQ")) {
                          setConfigProvider("gemini");
                        } else if (trimmed.startsWith("gsk_")) {
                          setConfigProvider("groq");
                        } else if (trimmed.startsWith("sk-")) {
                          setConfigProvider("openai");
                        }
                      }}
                      placeholder={
                        configProvider === "openai" ? "sk-proj-..." : configProvider === "gemini" ? "AIzaSy... / AQ...." : "gsk_..."
                      }
                      className="bg-slate-950 border-slate-800 text-slate-100 font-mono text-xs pr-10 focus-visible:ring-cyan-500/50"
                    />
                    <button
                      type="button"
                      onClick={() => setShowConfigKey(!showConfigKey)}
                      className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-200"
                    >
                      {showConfigKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                {configFeedback && (
                  <div
                    className={`p-3 rounded-xl text-xs flex items-center gap-2 ${
                      configFeedback.type === "success"
                        ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-300"
                        : "bg-rose-500/10 border border-rose-500/30 text-rose-300"
                    }`}
                  >
                    {configFeedback.type === "success" ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
                    )}
                    <span>{configFeedback.message}</span>
                  </div>
                )}
              </CardContent>
              <CardFooter className="flex justify-between border-t border-slate-800/80 pt-4">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleValidateConnection}
                  disabled={isValidatingConfig || !configApiKey.trim()}
                  className="text-xs flex items-center gap-1.5 border-slate-800 text-slate-300 hover:text-cyan-400"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${isValidatingConfig ? "animate-spin text-cyan-400" : ""}`} />
                  Test Connectivity
                </Button>
                <Button
                  type="submit"
                  size="sm"
                  variant="gradient"
                  disabled={isSavingConfig || !configApiKey.trim()}
                  className="text-xs font-semibold"
                >
                  {isSavingConfig ? "Encrypting & Storing..." : "Save & Encrypt Key"}
                </Button>
              </CardFooter>
            </form>
          </Card>

          {/* Key Rotation Card */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <form onSubmit={handleRotateCredential}>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <RefreshCw className="h-5 w-5 text-amber-400" />
                  <CardTitle className="text-lg text-white">Rotate Master API Key</CardTitle>
                </div>
                <CardDescription className="text-xs text-slate-400">
                  Zero-downtime key rotation. Replaces the ciphertext vault payload and invalidates the previous provider secret.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-slate-300">Replacement Secret Key</label>
                    {rotationKey.trim() && (
                      <span className="text-[11px] font-mono text-cyan-400">
                        Detected: {
                          rotationKey.trim().startsWith("AQ.") || rotationKey.trim().startsWith("AIza") || rotationKey.trim().startsWith("AQ")
                            ? "Google Gemini"
                            : rotationKey.trim().startsWith("gsk_")
                            ? "Groq Cloud"
                            : rotationKey.trim().startsWith("sk-")
                            ? "OpenAI"
                            : rotationProvider.toUpperCase()
                        }
                      </span>
                    )}
                  </div>
                  <div className="relative">
                    <Input
                      type={showRotationKey ? "text" : "password"}
                      value={rotationKey}
                      onChange={(e) => {
                        const val = e.target.value;
                        setRotationKey(val);
                        const trimmed = val.trim();
                        if (trimmed.startsWith("AQ.") || trimmed.startsWith("AIza") || trimmed.startsWith("AQ")) {
                          setRotationProvider("gemini");
                        } else if (trimmed.startsWith("gsk_")) {
                          setRotationProvider("groq");
                        } else if (trimmed.startsWith("sk-")) {
                          setRotationProvider("openai");
                        }
                      }}
                      placeholder="sk-proj-... / AIza... / AQ.... / gsk_..."
                      className="bg-slate-950 border-slate-800 text-slate-100 font-mono text-xs pr-10 focus-visible:ring-cyan-500/50"
                    />
                    <button
                      type="button"
                      onClick={() => setShowRotationKey(!showRotationKey)}
                      className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-200"
                    >
                      {showRotationKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                {rotationFeedback && (
                  <div
                    className={`p-3 rounded-xl text-xs flex items-center gap-2 ${
                      rotationFeedback.type === "success"
                        ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-300"
                        : "bg-rose-500/10 border border-rose-500/30 text-rose-300"
                    }`}
                  >
                    {rotationFeedback.type === "success" ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
                    )}
                    <span>{rotationFeedback.message}</span>
                  </div>
                )}
              </CardContent>
              <CardFooter className="flex justify-end border-t border-slate-800/80 pt-4">
                <Button
                  type="submit"
                  size="sm"
                  disabled={isRotating || !rotationKey.trim()}
                  className="bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold"
                >
                  {isRotating ? "Rotating Key..." : "Rotate Credential"}
                </Button>
              </CardFooter>
            </form>
          </Card>
        </div>
      )}

      {/* ========================================================================= */}
      {/* TAB 2: Employee Management & Bulk Import */}
      {/* ========================================================================= */}
      {activeTab === "employees" && (
        <div className="space-y-6">
          {/* Feedback Alert */}
          {employeeActionFeedback && (
            <div
              className={`p-3.5 rounded-xl text-xs flex items-center gap-2 ${
                employeeActionFeedback.type === "success"
                  ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-300"
                  : "bg-rose-500/10 border border-rose-500/30 text-rose-300"
              }`}
            >
              {employeeActionFeedback.type === "success" ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              ) : (
                <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
              )}
              <span>{employeeActionFeedback.message}</span>
            </div>
          )}

          {/* Bulk Import Card */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <UserPlus className="h-5 w-5 text-cyan-400" />
                  <CardTitle className="text-lg text-white">Bulk Provision Personnel (CSV / XLSX)</CardTitle>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={downloadSampleCSV}
                  className="text-xs flex items-center gap-1.5 border-slate-800 text-slate-300 hover:text-white"
                >
                  <Download className="h-3.5 w-3.5" />
                  Sample CSV Template
                </Button>
              </div>
              <CardDescription className="text-xs text-slate-400">
                Import employee rosters from validated CSV or XLSX files. Accounts are safely provisioned with individual access keys.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleImportEmployees} className="space-y-4">
                <div className="border-2 border-dashed border-slate-800/90 rounded-2xl p-6 text-center space-y-3 bg-slate-950/60 hover:bg-slate-950/90 hover:border-cyan-500/40 transition-all">
                  <FileSpreadsheet className="h-10 w-10 text-emerald-400 mx-auto" />
                  <div>
                    <p className="text-xs text-slate-200 font-medium">
                      Select or drop CSV or XLSX employee roster file
                    </p>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Required columns: <code>name</code> and <code>email</code>. Plaintext password columns are strictly rejected.
                    </p>
                  </div>

                  <input
                    type="file"
                    ref={fileInputRef}
                    accept=".csv,.xlsx"
                    onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                    className="hidden"
                  />

                  <div className="flex items-center justify-center gap-2 pt-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => fileInputRef.current?.click()}
                      className="text-xs border-slate-800 text-slate-300 hover:text-white"
                    >
                      <Upload className="h-3.5 w-3.5 mr-1.5" />
                      Browse Files
                    </Button>
                    {importFile && (
                      <span className="text-xs text-cyan-400 font-mono">
                        Selected: {importFile.name} ({(importFile.size / 1024).toFixed(1)} KB)
                      </span>
                    )}
                  </div>
                </div>

                {importError && (
                  <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />
                    <span>{importError}</span>
                  </div>
                )}

                <div className="flex justify-end">
                  <Button
                    type="submit"
                    size="sm"
                    variant="gradient"
                    disabled={isImporting || !importFile}
                    className="text-xs font-semibold"
                  >
                    {isImporting ? "Processing Roster..." : "Upload & Provision Accounts"}
                  </Button>
                </div>
              </form>

              {/* Import Summary Results */}
              {importSummary && (
                <div className="mt-4 p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3 text-xs">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800">
                    <span className="font-semibold text-slate-200">Import Summary: {importSummary.filename}</span>
                    <Badge variant="cyan" className="text-[10px] font-mono">
                      {importSummary.total_rows} Total Rows
                    </Badge>
                  </div>

                  <div className="grid grid-cols-3 gap-2">
                    <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
                      <span className="text-slate-400 block text-[11px] font-mono">Newly Provisioned</span>
                      <span className="text-emerald-400 font-bold text-base font-mono">
                        {importSummary.provisioned_count}
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/30">
                      <span className="text-slate-400 block text-[11px] font-mono">Existing Members</span>
                      <span className="text-cyan-400 font-bold text-base font-mono">
                        {importSummary.existing_count}
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30">
                      <span className="text-slate-400 block text-[11px] font-mono">Invalid / Rejected</span>
                      <span className="text-rose-400 font-bold text-base font-mono">
                        {importSummary.invalid_count}
                      </span>
                    </div>
                  </div>

                  <p className="text-[11px] text-slate-400">{importSummary.security_notice}</p>

                  {/* Provisioned Row Breakdown */}
                  <div className="max-h-48 overflow-y-auto space-y-1.5 pt-1">
                    {importSummary.results.map((r, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-[11px]"
                      >
                        <div className="flex items-center gap-2">
                          <Badge
                            variant={
                              r.status === "provisioned"
                                ? "emerald"
                                : r.status === "already_member"
                                ? "secondary"
                                : "danger"
                            }
                            className="text-[9px] px-1.5 py-0 font-mono"
                          >
                            {r.status}
                          </Badge>
                          <span className="font-medium text-slate-200">{r.name || r.email}</span>
                          <span className="text-slate-500 font-mono">({r.email})</span>
                        </div>
                        <span className="text-slate-400 text-[10px]">{r.reason}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Employee Roster Table */}
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-lg text-white">Personnel Directory</CardTitle>
                  <CardDescription className="text-xs text-slate-400">
                    All authenticated personnel and administrator accounts bound to your organization tenant.
                  </CardDescription>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={fetchEmployees}
                  disabled={isLoadingEmployees}
                  className="text-xs border-slate-800 text-slate-300 hover:text-white"
                >
                  <RefreshCw className={`h-3.5 w-3.5 mr-1 ${isLoadingEmployees ? "animate-spin" : ""}`} />
                  Refresh
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {isLoadingEmployees ? (
                <div className="py-8 text-center text-xs text-slate-500">
                  <RefreshCw className="h-5 w-5 animate-spin mx-auto mb-2 text-cyan-400" />
                  Loading personnel roster...
                </div>
              ) : employees.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-500">
                  No employees imported yet. Use the bulk provision tool above to onboard personnel.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="border-slate-800 hover:bg-transparent">
                        <TableHead className="text-xs text-slate-400">Personnel</TableHead>
                        <TableHead className="text-xs text-slate-400">Role</TableHead>
                        <TableHead className="text-xs text-slate-400">Status</TableHead>
                        <TableHead className="text-xs text-slate-400">Provisioned</TableHead>
                        <TableHead className="text-xs text-slate-400 text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {employees.map((emp) => (
                        <TableRow key={emp.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                          <TableCell>
                            <div>
                              <p className="font-medium text-slate-200 text-xs">{emp.full_name || "Employee"}</p>
                              <p className="text-[11px] text-slate-500 font-mono">{emp.email}</p>
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline" className="text-[10px] capitalize font-mono border-slate-800 text-slate-300">
                              {emp.role}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            {emp.is_active ? (
                              <Badge variant="emerald" className="text-[10px] font-mono">
                                Active
                              </Badge>
                            ) : (
                              <Badge variant="danger" className="text-[10px] font-mono">
                                Deactivated
                              </Badge>
                            )}
                          </TableCell>
                          <TableCell className="text-xs text-slate-500 font-mono">
                            {new Date(emp.created_at).toLocaleDateString()}
                          </TableCell>
                          <TableCell className="text-right">
                            {emp.role !== "admin" && (
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleToggleEmployeeStatus(emp)}
                                className={`text-xs h-7 px-2 font-mono ${
                                  emp.is_active
                                    ? "text-rose-400 hover:text-rose-300 hover:bg-rose-500/10"
                                    : "text-emerald-400 hover:text-emerald-300 hover:bg-emerald-500/10"
                                }`}
                              >
                                {emp.is_active ? "Deactivate" : "Reactivate"}
                              </Button>
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* ========================================================================= */}
      {/* TAB 3: Organization Profile */}
      {/* ========================================================================= */}
      {activeTab === "organization" && (
        <div className="space-y-6">
          <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
            <form onSubmit={handleUpdateOrg}>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Building2 className="h-5 w-5 text-cyan-400" />
                    <CardTitle className="text-lg text-white">Tenant Organization Profile</CardTitle>
                  </div>
                  <Badge variant="cyan" className="font-mono text-[10px]">
                    ID: {org?.id?.substring(0, 8)}...
                  </Badge>
                </div>
                <CardDescription className="text-xs text-slate-400">
                  Identity, isolation perimeter, and organization tenant configuration.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-300">Organization Name</label>
                  <Input
                    value={editOrgName}
                    onChange={(e) => setEditOrgName(e.target.value)}
                    className="bg-slate-950 border-slate-800 text-slate-100 text-sm focus-visible:ring-cyan-500/50"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-slate-400">Tenant Slug</label>
                    <Input
                      value={org?.slug || ""}
                      disabled
                      className="bg-slate-950/60 border-slate-800 text-slate-400 font-mono text-xs"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-slate-400">Account Authorization Status</label>
                    <Input
                      value={org?.is_active ? "Active & Authorized" : "Suspended"}
                      disabled
                      className="bg-slate-950/60 border-slate-800 text-emerald-400 text-xs font-medium font-mono"
                    />
                  </div>
                </div>

                {orgFeedback && (
                  <div
                    className={`p-3 rounded-xl text-xs flex items-center gap-2 ${
                      orgFeedback.type === "success"
                        ? "bg-emerald-500/10 border border-emerald-500/30 text-emerald-300"
                        : "bg-rose-500/10 border border-rose-500/30 text-rose-300"
                    }`}
                  >
                    {orgFeedback.type === "success" ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
                    )}
                    <span>{orgFeedback.message}</span>
                  </div>
                )}
              </CardContent>
              <CardFooter className="flex justify-end border-t border-slate-800/80 pt-4">
                <Button
                  type="submit"
                  size="sm"
                  variant="gradient"
                  disabled={isUpdatingOrg || !editOrgName.trim()}
                  className="text-xs font-semibold"
                >
                  {isUpdatingOrg ? "Updating..." : "Save Profile"}
                </Button>
              </CardFooter>
            </form>
          </Card>
        </div>
      )}
    </div>
  );
}
