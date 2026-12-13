"use client";

import React, { useState, useRef, useEffect } from "react";
import {
  Send,
  ShieldCheck,
  ShieldAlert,
  Bot,
  User,
  Sparkles,
  AlertTriangle,
  Info,
  CheckCircle2,
  Lock,
  RefreshCw,
  Paperclip,
  X,
  FileText,
  FileSpreadsheet,
  FileCode,
  Image as ImageIcon,
  Copy,
  Check,
  Trash2,
  UploadCloud,
  Shield,
  Zap,
  Key,
  Eye,
  EyeOff,
} from "lucide-react";
import { API_BASE_URL, APP_NAME } from "@/lib/constants";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface FindingItem {
  category: string;
  rule_name: string;
  confidence: number;
  severity: string;
  reason: string;
  is_obfuscated?: boolean;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  attachmentName?: string;
  attachmentSize?: string;
  attachmentCategory?: "document" | "spreadsheet" | "image" | "source_code" | "unknown";
  ocrApplied?: boolean;
  verdict?: "ALLOW" | "REDACT" | "BLOCK" | "REVIEW";
  isBlocked?: boolean;
  explanation?: string;
  findings?: FindingItem[];
  sanitizedPrompt?: string | null;
  latencyMs?: number;
  modelUsed?: string;
  timestamp: string;
}

const SUPPORTED_EXTENSIONS = [
  // Documents
  ".pdf", ".docx", ".txt", ".md", ".rtf",
  // Spreadsheets
  ".xlsx", ".xls", ".csv", ".tsv",
  // Images
  ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff",
  // Source Code
  ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".c", ".cpp", ".h", ".go", ".rs", ".sql", ".sh", ".html", ".css", ".json", ".yaml", ".yml"
];

const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

const EXAMPLE_PROMPTS = [
  {
    title: "Document Analysis",
    prompt: "Summarize the key compliance policies and risk mitigation strategies in this report.",
  },
  {
    title: "Code Review",
    prompt: "Review this Python code snippet for SQL injection and insecure credential storage vulnerabilities.",
  },
  {
    title: "Spreadsheet Analytics",
    prompt: "Analyze the attached quarterly revenue table and calculate the year-over-year growth trend.",
  },
  {
    title: "PII Masking Test",
    prompt: "Process this customer inquiry for John Doe with SSN 000-12-3456 and email john@example.com safely.",
  },
];

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "initial_sys",
      role: "assistant",
      content:
        `Welcome to the ${APP_NAME} Enterprise AI Sandbox. All queries and uploaded file attachments are inspected in real time by your organization's active defense gateway. Confidential data (SSNs, API keys, passwords) is automatically redacted, and adversarial prompt injections or malicious payloads are blocked before reaching upstream foundation models.`,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    },
  ]);

  const [inputPrompt, setInputPrompt] = useState("");
  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState<string>("");
  const [activeModel, setActiveModel] = useState("gpt-4o");
  const [copiedMsgId, setCopiedMsgId] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  // Tenant / User Context
  const [userRole, setUserRole] = useState<string>("employee");
  const [userEmail, setUserEmail] = useState<string>("employee@org.com");
  const [orgName, setOrgName] = useState<string>("Your Enterprise");

  // API Key (BYOK) State
  const [customApiKey, setCustomApiKey] = useState<string>("");
  const [tempApiKey, setTempApiKey] = useState<string>("");
  const [showApiKeyModal, setShowApiKeyModal] = useState<boolean>(false);
  const [showKeySecret, setShowKeySecret] = useState<boolean>(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const token = localStorage.getItem("sentinel_token");
      const role = localStorage.getItem("sentinel_role");
      const email = localStorage.getItem("sentinel_email");
      const org = localStorage.getItem("sentinel_org_name");
      const savedApiKey = sessionStorage.getItem("nyxata_sandbox_api_key") || "";

      if (!token) {
        window.location.href = "/login";
        return;
      }

      if (role) setUserRole(role);
      if (email) setUserEmail(email);
      if (org) setOrgName(org);
      if (savedApiKey) {
        setCustomApiKey(savedApiKey);
        setTempApiKey(savedApiKey);
      }
    }
  }, []);

  const detectProviderFromKey = (key: string): "openai" | "gemini" | "groq" | null => {
    const k = key.trim();
    if (k.startsWith("gsk_")) return "groq";
    if (k.startsWith("AIza") || k.startsWith("AQ.") || k.startsWith("AQ")) return "gemini";
    if (k.startsWith("sk-") || k.startsWith("sess-") || k.startsWith("org-")) return "openai";
    return null;
  };

  const handleSaveApiKey = () => {
    const trimmed = tempApiKey.trim();
    setCustomApiKey(trimmed);
    if (typeof window !== "undefined") {
      if (trimmed) {
        sessionStorage.setItem("nyxata_sandbox_api_key", trimmed);
      } else {
        sessionStorage.removeItem("nyxata_sandbox_api_key");
      }
    }
    // Auto-switch model to match detected provider
    const detected = detectProviderFromKey(trimmed);
    if (detected === "groq" && !activeModel.includes("llama")) {
      setActiveModel("llama-3.3-70b-versatile");
    } else if (detected === "gemini" && !activeModel.includes("gemini")) {
      setActiveModel("gemini-2.5-flash");
    } else if (detected === "openai" && !activeModel.includes("gpt")) {
      setActiveModel("gpt-4o");
    }
    setShowApiKeyModal(false);
  };

  const handleClearApiKey = () => {
    setCustomApiKey("");
    setTempApiKey("");
    if (typeof window !== "undefined") {
      sessionStorage.removeItem("nyxata_sandbox_api_key");
    }
    setShowApiKeyModal(false);
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // Determine file category from extension
  const getFileCategory = (filename: string): "document" | "spreadsheet" | "image" | "source_code" | "unknown" => {
    const ext = "." + filename.split(".").pop()?.toLowerCase();
    if ([".pdf", ".docx", ".txt", ".md", ".rtf"].includes(ext)) return "document";
    if ([".xlsx", ".xls", ".csv", ".tsv"].includes(ext)) return "spreadsheet";
    if ([".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"].includes(ext)) return "image";
    if (
      [
        ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".c", ".cpp", ".h",
        ".go", ".rs", ".sql", ".sh", ".html", ".css", ".json", ".yaml", ".yml",
      ].includes(ext)
    ) {
      return "source_code";
    }
    return "unknown";
  };

  const validateAndStageFile = (file: File) => {
    setFileError(null);
    const ext = "." + file.name.split(".").pop()?.toLowerCase();

    // Check disallowed executables
    if ([".exe", ".bat", ".cmd", ".dll", ".scr", ".vbs", ".msi", ".com", ".pif"].includes(ext)) {
      setFileError(`Executable files (${ext}) are strictly prohibited by enterprise security policy.`);
      return;
    }

    // Check supported extension
    if (!SUPPORTED_EXTENSIONS.includes(ext)) {
      setFileError(
        `Unsupported format (${ext}). Supported formats: PDF, DOCX, TXT, MD, XLSX, CSV, Images (OCR), and Source Code.`
      );
      return;
    }

    // Check size limit
    if (file.size > MAX_FILE_SIZE_BYTES) {
      const sizeMB = (file.size / (1024 * 1024)).toFixed(1);
      setFileError(`File size (${sizeMB} MB) exceeds maximum allowed limit of 10 MB.`);
      return;
    }

    setAttachedFile(file);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndStageFile(e.dataTransfer.files[0]);
    }
  };

  const copyToClipboard = async (text: string, msgId: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedMsgId(msgId);
      setTimeout(() => setCopiedMsgId(null), 2000);
    } catch {
      // fallback
    }
  };

  const clearConversation = () => {
    setMessages([
      {
        id: "initial_sys",
        role: "assistant",
        content:
          `Sandbox conversation reset. All new queries and uploaded attachments continue to be securely inspected by ${APP_NAME} backend gateway.`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      },
    ]);
    setAttachedFile(null);
    setFileError(null);
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if ((!inputPrompt.trim() && !attachedFile) || loading) return;

    setFileError(null);
    const userMsgText =
      inputPrompt.trim() ||
      (attachedFile ? `Please inspect and summarize the attached ${attachedFile.name}.` : "");
    const fileToSend = attachedFile;
    const fileCategory = fileToSend ? getFileCategory(fileToSend.name) : undefined;
    const formattedSize = fileToSend ? `${(fileToSend.size / 1024).toFixed(1)} KB` : undefined;

    setInputPrompt("");
    setAttachedFile(null);

    const userMessage: ChatMessage = {
      id: `usr_${Date.now()}`,
      role: "user",
      content: userMsgText,
      attachmentName: fileToSend?.name,
      attachmentSize: formattedSize,
      attachmentCategory: fileCategory,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);
    setLoadingStep("Inspecting input & file for malware, prompt injection, and PII...");

    const token = typeof window !== "undefined" ? localStorage.getItem("sentinel_token") : null;

    try {
      let res: Response;

      const activeKey = customApiKey.trim();

      if (fileToSend) {
        // Multi-part attachment chat via gateway
        setLoadingStep(`Inspecting attachment '${fileToSend.name}' and extracting content...`);
        const formData = new FormData();
        formData.append("prompt", userMsgText);
        formData.append("file", fileToSend);
        formData.append("model", activeModel);
        formData.append("temperature", "0.7");
        if (activeKey) {
          formData.append("api_key", activeKey);
        }

        const headers: Record<string, string> = {
          Authorization: token ? `Bearer ${token}` : "",
        };
        if (activeKey) {
          headers["X-AI-API-Key"] = activeKey;
        }

        res = await fetch(`${API_BASE_URL}/ai/chat/with-attachment`, {
          method: "POST",
          headers,
          body: formData,
        });
      } else {
        // Conversational chat via gateway
        setLoadingStep("Evaluating prompt against active company policies and guardrails...");
        const historyPayload = messages
          .filter((m) => m.role === "user" || m.role === "assistant")
          .slice(-6)
          .map((m) => ({ role: m.role, content: m.content }));

        const headers: Record<string, string> = {
          "Content-Type": "application/json",
          Authorization: token ? `Bearer ${token}` : "",
        };
        if (activeKey) {
          headers["X-AI-API-Key"] = activeKey;
        }

        res = await fetch(`${API_BASE_URL}/ai/chat`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            prompt: userMsgText,
            messages: historyPayload,
            model: activeModel,
            temperature: 0.7,
            api_key: activeKey || undefined,
          }),
        });
      }

      setLoadingStep("Validating model output guardrails and formatting response...");

      // Handle 401 Unauthorized
      if (res.status === 401) {
        if (typeof window !== "undefined") {
          localStorage.removeItem("sentinel_token");
          localStorage.removeItem("auth_token");
          window.location.href = "/login";
        }
        return;
      }

      // Handle 403 Forbidden (Deactivated org or user)
      if (res.status === 403) {
        const errJson = await res.json().catch(() => ({ detail: "Access denied." }));
        const forbiddenMsg: ChatMessage = {
          id: `ast_${Date.now()}`,
          role: "assistant",
          content: `⛔ [ACCESS FORBIDDEN]: ${errJson.detail || "Your organization or user account is currently deactivated."}`,
          verdict: "BLOCK",
          isBlocked: true,
          explanation: errJson.detail,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        };
        setMessages((prev) => [...prev, forbiddenMsg]);
        return;
      }

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail?.message || data.detail || `Gateway error (${res.status})`);
      }

      if (data.is_blocked) {
        // Request or attachment was BLOCKED by the security gateway
        const blockedMessage: ChatMessage = {
          id: `ast_${Date.now()}`,
          role: "assistant",
          content: data.explanation || "Request blocked by enterprise security guardrail.",
          verdict: "BLOCK",
          isBlocked: true,
          explanation: data.explanation,
          findings: data.findings || [],
          latencyMs: data.latency_ms,
          modelUsed: data.model_used,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        };
        setMessages((prev) => [...prev, blockedMessage]);
      } else {
        // Request ALLOWED or REDACTED
        const assistantMessage: ChatMessage = {
          id: `ast_${Date.now()}`,
          role: "assistant",
          content: data.ai_response || "Prompt processed successfully.",
          verdict: data.verdict,
          isBlocked: false,
          explanation: data.explanation,
          findings: data.findings || [],
          sanitizedPrompt: data.sanitized_prompt,
          ocrApplied: data.metadata?.ocr_applied,
          latencyMs: data.latency_ms,
          modelUsed: data.model_used,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        };
        setMessages((prev) => [...prev, assistantMessage]);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to reach secure AI gateway.";
      const errorMessage: ChatMessage = {
        id: `err_${Date.now()}`,
        role: "assistant",
        content: `Communication fault: ${msg}`,
        verdict: "BLOCK",
        isBlocked: true,
        explanation: msg,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
      setLoadingStep("");
    }
  };

  const getFileIcon = (category?: string) => {
    switch (category) {
      case "spreadsheet":
        return <FileSpreadsheet className="h-4 w-4 text-emerald-400" />;
      case "image":
        return <ImageIcon className="h-4 w-4 text-purple-400" />;
      case "source_code":
        return <FileCode className="h-4 w-4 text-cyan-400" />;
      default:
        return <FileText className="h-4 w-4 text-blue-400" />;
    }
  };

  const getSeverityBadgeVariant = (severity: string) => {
    switch (severity.toUpperCase()) {
      case "CRITICAL":
        return "danger";
      case "HIGH":
        return "destructive";
      case "MEDIUM":
        return "warning";
      default:
        return "secondary";
    }
  };

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      className="relative h-[calc(100vh-6.5rem)] flex flex-col max-w-5xl mx-auto space-y-4"
    >
      {/* Drag & Drop Cyber Overlay */}
      {isDragging && (
        <div className="absolute inset-0 z-50 bg-[#030712]/90 backdrop-blur-md border-2 border-dashed border-cyan-500 rounded-2xl flex flex-col items-center justify-center pointer-events-none space-y-3 shadow-glow-cyan">
          <div className="p-4 rounded-2xl bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 animate-bounce">
            <UploadCloud className="h-10 w-10" />
          </div>
          <p className="text-lg font-bold text-white tracking-wide">Drop file to attach &amp; inspect</p>
          <p className="text-xs text-cyan-300 font-mono">
            PDF, DOCX, Spreadsheets, Images (OCR), and Source Code supported (Max 10MB)
          </p>
        </div>
      )}

      {/* Top Header & Security Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between px-5 py-3.5 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-xl shadow-xl gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-600/20 text-cyan-400 border border-cyan-500/30 shadow-glow-cyan/20">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="font-bold text-sm text-white flex items-center gap-1.5">
                <span>{APP_NAME}</span>
                <span className="text-slate-400 font-normal">AI Sandbox</span>
              </h1>
              <Badge variant="emerald" className="text-[10px] font-mono">
                Firewall Live
              </Badge>
              <Badge variant="outline" className="text-[10px] text-slate-400 border-slate-800 font-mono">
                Zero-Bypass Gateway
              </Badge>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Tenant: <span className="text-slate-200 font-medium">{orgName}</span> &bull; Personnel:{" "}
              <span className="text-cyan-400 font-mono">{userEmail}</span>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Provider API Key BYOK Button */}
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => {
              setTempApiKey(customApiKey);
              setShowApiKeyModal(true);
            }}
            className={`h-8 px-2.5 rounded-xl border text-xs font-mono transition flex items-center gap-1.5 ${
              customApiKey
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20 shadow-glow-emerald/10"
                : "bg-slate-950/80 border-slate-800/80 text-slate-300 hover:text-white hover:bg-slate-800"
            }`}
            title="Configure upstream AI API key"
          >
            <Key className="h-3.5 w-3.5 text-cyan-400" />
            <span className="hidden md:inline">
              {customApiKey
                ? `${(detectProviderFromKey(customApiKey) || "AI").toUpperCase()} Active`
                : "API Key"}
            </span>
            {customApiKey ? (
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
            ) : (
              <span className="hidden md:inline text-[10px] text-slate-500 font-normal">(Org)</span>
            )}
          </Button>

          {/* Provider Model Selector */}
          <div className="flex items-center gap-1.5 bg-slate-950/80 border border-slate-800/80 rounded-xl px-2.5 py-1.5 text-xs">
            <Bot className="h-3.5 w-3.5 text-cyan-400" />
            <select
              value={activeModel}
              onChange={(e) => setActiveModel(e.target.value)}
              className="bg-transparent text-slate-200 focus:outline-none cursor-pointer pr-1 text-xs font-mono"
            >
              <option value="gpt-4o" className="bg-slate-900 text-white">OpenAI GPT-4o</option>
              <option value="gpt-4o-mini" className="bg-slate-900 text-white">OpenAI GPT-4o Mini</option>
              <option value="gemini-2.5-flash" className="bg-slate-900 text-white">Google Gemini 2.5 Flash</option>
              <option value="gemini-2.5-pro" className="bg-slate-900 text-white">Google Gemini 2.5 Pro</option>
              <option value="gemini-1.5-pro" className="bg-slate-900 text-white">Google Gemini 1.5 Pro</option>
              <option value="gemini-1.5-flash" className="bg-slate-900 text-white">Google Gemini 1.5 Flash</option>
              <option value="llama-3.3-70b-versatile" className="bg-slate-900 text-white">Groq Llama 3.3 70B</option>
              <option value="llama-3.1-8b-instant" className="bg-slate-900 text-white">Groq Llama 3.1 8B</option>
            </select>
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={clearConversation}
            className="text-xs text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 h-8 px-2.5 rounded-xl transition"
            title="Reset sandbox conversation"
          >
            <Trash2 className="h-3.5 w-3.5 mr-1" />
            <span className="hidden sm:inline">Reset</span>
          </Button>
        </div>
      </div>

      {/* API Key BYOK Modal */}
      {showApiKeyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md animate-in fade-in">
          <div className="w-full max-w-md rounded-2xl bg-slate-950 border border-slate-800 p-6 shadow-2xl shadow-cyan-950/40 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800/80">
              <div className="flex items-center gap-2.5 text-white font-bold text-sm">
                <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 shadow-glow-cyan/20">
                  <Key className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-white text-sm font-bold">AI Provider API Key (BYOK)</h3>
                  <p className="text-[11px] text-slate-400 font-normal">Auto-detects ChatGPT, Gemini, or Groq</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowApiKeyModal(false)}
                className="text-slate-400 hover:text-white p-1.5 rounded-lg hover:bg-slate-800 transition"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed">
              When your prompt passes security checkup, NYXATA automatically detects your key type and calls the corresponding AI model to return live responses.
            </p>

            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/60 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-400 font-medium">Auto-Detection:</span>
                {tempApiKey.trim() ? (
                  detectProviderFromKey(tempApiKey) === "groq" ? (
                    <span className="font-mono text-purple-400 font-semibold flex items-center gap-1">
                      <Zap className="h-3 w-3 text-purple-400" /> Groq Cloud (Llama 3.3)
                    </span>
                  ) : detectProviderFromKey(tempApiKey) === "gemini" ? (
                    <span className="font-mono text-amber-400 font-semibold flex items-center gap-1">
                      <Sparkles className="h-3 w-3 text-amber-400" /> Google Gemini (Gemini 2.5 Flash)
                    </span>
                  ) : detectProviderFromKey(tempApiKey) === "openai" ? (
                    <span className="font-mono text-emerald-400 font-semibold flex items-center gap-1">
                      <CheckCircle2 className="h-3 w-3 text-emerald-400" /> OpenAI ChatGPT (GPT-4o)
                    </span>
                  ) : (
                    <span className="font-mono text-slate-300">Custom Provider Key</span>
                  )
                ) : (
                  <span className="font-mono text-slate-500">Awaiting input...</span>
                )}
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-400 font-medium">Security Guardrail:</span>
                <span className="text-emerald-400 font-mono text-[11px] flex items-center gap-1">
                  <ShieldCheck className="h-3 w-3" /> Mandatory Fail-Closed
                </span>
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-medium text-slate-300 block">
                API Key (ChatGPT, Gemini, or Groq)
              </label>
              <div className="relative">
                <input
                  type={showKeySecret ? "text" : "password"}
                  value={tempApiKey}
                  onChange={(e) => setTempApiKey(e.target.value)}
                  placeholder="Paste sk-... (OpenAI), AIza... (Gemini), or gsk_... (Groq)"
                  className="w-full rounded-xl bg-slate-900 border border-slate-700/80 px-3.5 py-2.5 pr-10 text-xs font-mono text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 transition"
                />
                <button
                  type="button"
                  onClick={() => setShowKeySecret(!showKeySecret)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-white transition"
                  title={showKeySecret ? "Hide key" : "Show key"}
                >
                  {showKeySecret ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <p className="text-[11px] text-slate-500">
                Leave empty to fallback to your organization&#39;s configured master API key.
              </p>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-slate-800/60">
              {customApiKey ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handleClearApiKey}
                  className="text-xs text-rose-400 hover:bg-rose-500/10 hover:text-rose-300 h-8 px-2.5"
                >
                  Clear Key
                </Button>
              ) : (
                <span />
              )}

              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowApiKeyModal(false)}
                  className="text-xs text-slate-400 hover:text-white h-8 px-3"
                >
                  Cancel
                </Button>
                <Button
                  type="button"
                  variant="cyber"
                  size="sm"
                  onClick={handleSaveApiKey}
                  className="text-xs bg-cyan-600 hover:bg-cyan-500 text-white font-medium h-8 px-4 rounded-xl shadow-glow-cyan/20"
                >
                  Save Key
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Messages Stream */}
      <div className="flex-1 overflow-y-auto px-1 space-y-4 pr-2">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {msg.role !== "user" && (
              <div
                className={`p-2 rounded-xl shrink-0 h-9 w-9 flex items-center justify-center shadow-lg ${
                  msg.isBlocked
                    ? "bg-rose-500/10 text-rose-400 border border-rose-500/30 shadow-glow-rose/20"
                    : "bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 shadow-glow-cyan/20"
                }`}
              >
                {msg.isBlocked ? <ShieldAlert className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
              </div>
            )}

            <div
              className={`max-w-[85%] rounded-2xl px-5 py-4 text-sm space-y-3 shadow-xl backdrop-blur-xl ${
                msg.role === "user"
                  ? "bg-gradient-to-r from-cyan-600 to-blue-600 text-white rounded-tr-none shadow-glow-cyan/20 font-medium"
                  : msg.isBlocked
                  ? "bg-rose-950/20 border border-rose-500/30 text-rose-100 rounded-tl-none shadow-glow-rose/10"
                  : "bg-slate-900/70 border border-slate-800/80 text-slate-100 rounded-tl-none"
              }`}
            >
              {/* User Attachment Chip */}
              {msg.attachmentName && (
                <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-black/40 border border-white/10 text-xs font-mono">
                  {getFileIcon(msg.attachmentCategory)}
                  <span className="font-medium truncate">{msg.attachmentName}</span>
                  {msg.attachmentSize && (
                    <span className="text-white/60 text-[11px]">({msg.attachmentSize})</span>
                  )}
                </div>
              )}

              {/* Message Content */}
              {msg.isBlocked ? (
                <div className="space-y-3">
                  <div className="flex items-start gap-2.5 text-rose-300 bg-rose-950/40 p-3 rounded-xl border border-rose-500/30">
                    <ShieldAlert className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
                    <div className="space-y-1">
                      <p className="font-bold text-sm text-rose-200">
                        Inference Blocked by NYXATA Security Policy
                      </p>
                      <p className="text-xs text-rose-300 leading-relaxed">{msg.content}</p>
                    </div>
                  </div>

                  {/* Structured Security Findings Breakdown */}
                  {msg.findings && msg.findings.length > 0 && (
                    <div className="space-y-2 pt-1">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-rose-400 font-mono">
                        Detected Policy Violations &amp; Threat Signals
                      </p>
                      <div className="space-y-1.5">
                        {msg.findings.map((finding, idx) => (
                          <div
                            key={idx}
                            className="bg-black/40 border border-rose-900/40 p-2.5 rounded-xl space-y-1 text-xs"
                          >
                            <div className="flex items-center justify-between gap-2 flex-wrap">
                              <span className="font-semibold text-rose-200">
                                {finding.rule_name || "Security Rule Trigger"}
                              </span>
                              <div className="flex items-center gap-1.5">
                                <Badge
                                  variant={getSeverityBadgeVariant(finding.severity)}
                                  className="text-[10px] px-1.5 py-0"
                                >
                                  {finding.severity}
                                </Badge>
                                <span className="text-[10px] text-slate-400 font-mono">
                                  Confidence: {(finding.confidence * 100).toFixed(0)}%
                                </span>
                              </div>
                            </div>
                            <p className="text-xs text-rose-300/90">{finding.reason}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Compliance Guidance Notice */}
                  <div className="text-[11px] text-slate-400 bg-slate-950/60 p-2.5 rounded-xl border border-slate-800 flex items-start gap-2">
                    <Info className="h-3.5 w-3.5 text-cyan-400 shrink-0 mt-0.5" />
                    <span>
                      Company security guardrails protect corporate data and AI models against injection
                      attacks and data loss. Please reformulate your prompt without restricted terms or
                      sensitive information.
                    </span>
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>

                  {/* Sanitized Prompt Warning for REDACT Verdict */}
                  {msg.sanitizedPrompt && (
                    <div className="text-xs bg-amber-500/10 text-amber-300 p-3 rounded-xl border border-amber-500/30 space-y-1.5">
                      <div className="flex items-center gap-1.5 font-semibold text-amber-200">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
                        <span>Data Loss Prevention (DLP) Redaction Applied</span>
                      </div>
                      <p className="text-[11px] text-amber-300/80">
                        Sensitive elements were masked before forwarding to upstream model:
                      </p>
                      <code className="block bg-black/50 p-2 rounded-lg text-[11px] font-mono text-amber-200 overflow-x-auto border border-amber-500/20">
                        &quot;{msg.sanitizedPrompt}&quot;
                      </code>
                    </div>
                  )}
                </div>
              )}

              {/* Message Telemetry Footer */}
              {msg.role === "assistant" && (
                <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between gap-2 flex-wrap text-[11px] text-slate-400">
                  <div className="flex items-center gap-2 flex-wrap">
                    {msg.verdict && (
                      <Badge
                        variant={
                          msg.verdict === "BLOCK"
                            ? "danger"
                            : msg.verdict === "REDACT"
                            ? "amber"
                            : "emerald"
                        }
                        className="text-[10px] px-1.5 py-0"
                      >
                        Verdict: {msg.verdict}
                      </Badge>
                    )}

                    {msg.ocrApplied && (
                      <Badge
                        variant="violet"
                        className="text-[10px] px-1.5 py-0"
                      >
                        OCR Extracted
                      </Badge>
                    )}

                    {msg.modelUsed && (
                      <span className="font-mono text-[10px] text-slate-400">Model: {msg.modelUsed}</span>
                    )}

                    {msg.latencyMs && (
                      <span className="font-mono text-[10px] text-cyan-400">
                        {msg.latencyMs}ms
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => copyToClipboard(msg.content, msg.id)}
                      className="hover:text-cyan-400 transition p-1"
                      title="Copy response"
                    >
                      {copiedMsgId === msg.id ? (
                        <Check className="h-3 w-3 text-emerald-400" />
                      ) : (
                        <Copy className="h-3 w-3" />
                      )}
                    </button>
                    <span className="text-[10px] font-mono text-slate-500">{msg.timestamp}</span>
                  </div>
                </div>
              )}

              {msg.role === "user" && (
                <div className="text-[10px] text-right text-cyan-200/80 font-mono">
                  {msg.timestamp}
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Loading State with Security Stages */}
        {loading && (
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 shrink-0 shadow-glow-cyan/20">
              <Bot className="h-5 w-5 animate-pulse" />
            </div>
            <div className="p-4 bg-slate-900/80 border border-slate-800 rounded-2xl rounded-tl-none text-xs space-y-2 max-w-md shadow-xl backdrop-blur-xl">
              <div className="flex items-center gap-2 text-white font-semibold">
                <RefreshCw className="h-3.5 w-3.5 text-cyan-400 animate-spin" />
                <span>{APP_NAME} Gateway Processing</span>
              </div>
              <p className="text-slate-400 text-[11px] leading-relaxed">{loadingStep}</p>
              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-gradient-to-r from-cyan-500 to-blue-500 h-full w-2/3 animate-pulse" />
              </div>
            </div>
          </div>
        )}

        {/* Example Starter Prompts (Shown on fresh conversation) */}
        {messages.length === 1 && !loading && (
          <div className="py-4 space-y-3">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider font-mono">
              Tested Scenarios &amp; Safe Prompts
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {EXAMPLE_PROMPTS.map((ex, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => setInputPrompt(ex.prompt)}
                  className="p-3.5 text-left rounded-xl bg-slate-900/60 border border-slate-800/80 hover:border-cyan-500/50 hover:bg-slate-900/90 transition text-xs space-y-1 group backdrop-blur-xl"
                >
                  <p className="font-semibold text-slate-200 group-hover:text-cyan-400 transition">
                    {ex.title}
                  </p>
                  <p className="text-slate-400 line-clamp-2 text-[11px]">{ex.prompt}</p>
                </button>
              ))}
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* File Error Alert */}
      {fileError && (
        <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-200 flex items-center justify-between backdrop-blur-xl">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />
            <span>{fileError}</span>
          </div>
          <button
            type="button"
            onClick={() => setFileError(null)}
            className="text-rose-400 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Input Bar & Attachment Preview */}
      <div className="space-y-2">
        {attachedFile && (
          <div className="flex items-center gap-2 p-2.5 bg-slate-900/80 border border-slate-800 rounded-xl text-xs w-fit shadow-lg backdrop-blur-xl">
            {getFileIcon(getFileCategory(attachedFile.name))}
            <span className="font-mono text-slate-200 font-medium truncate max-w-xs">
              {attachedFile.name}
            </span>
            <span className="text-slate-400 text-[11px]">
              ({(attachedFile.size / 1024).toFixed(1)} KB)
            </span>
            <Badge variant="cyan" className="text-[10px] capitalize px-1.5 py-0 font-mono">
              {getFileCategory(attachedFile.name).replace("_", " ")}
            </Badge>
            <button
              type="button"
              onClick={() => setAttachedFile(null)}
              className="text-slate-400 hover:text-rose-400 ml-1 p-0.5 rounded transition"
              title="Remove attachment"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <form onSubmit={handleSendMessage} className="flex gap-2 items-center">
          <input
            type="file"
            ref={fileInputRef}
            onChange={(e) => {
              if (e.target.files?.[0]) {
                validateAndStageFile(e.target.files[0]);
              }
            }}
            className="hidden"
            accept={SUPPORTED_EXTENSIONS.join(",")}
          />

          <Button
            type="button"
            variant="outline"
            size="default"
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
            title="Attach Document, Spreadsheet, Image (OCR), or Source Code"
            className="h-12 w-12 p-0 rounded-xl border-slate-800 bg-slate-900/80 hover:bg-slate-800/80 shrink-0 text-slate-400 hover:text-cyan-400 transition"
          >
            <Paperclip className="h-5 w-5" />
          </Button>

          <div className="relative flex-1">
            <input
              type="text"
              value={inputPrompt}
              onChange={(e) => setInputPrompt(e.target.value)}
              disabled={loading}
              placeholder={
                attachedFile
                  ? `Instruction to execute with '${attachedFile.name}'...`
                  : "Query AI model, or attach documents, spreadsheets, images, source code..."
              }
              className="w-full h-12 px-4 pr-10 bg-slate-900/80 border border-slate-800/80 rounded-xl text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500/80 focus:ring-1 focus:ring-cyan-500/50 shadow-xl backdrop-blur-xl transition"
            />
            {inputPrompt.length > 0 && (
              <span className="absolute right-3 top-4 text-[10px] text-slate-500 font-mono">
                {inputPrompt.length}
              </span>
            )}
          </div>

          <Button
            type="submit"
            variant="gradient"
            disabled={loading || (!inputPrompt.trim() && !attachedFile)}
            className="h-12 px-5 rounded-xl font-medium text-sm flex items-center gap-2 shadow-xl transition shrink-0"
          >
            <span>Send</span>
            <Send className="h-4 w-4" />
          </Button>
        </form>

        {/* Security Assurance Footer */}
        <div className="flex items-center justify-between text-[11px] text-slate-500 px-2 pt-1">
          <div className="flex items-center gap-1.5">
            <Lock className="h-3 w-3 text-emerald-400" />
            <span>End-to-End {APP_NAME} Guardrails &bull; Zero Raw Secret Forwarding</span>
          </div>
          <span className="hidden sm:inline font-mono text-[10px]">Max attachment: 10 MB</span>
        </div>
      </div>
    </div>
  );
}
