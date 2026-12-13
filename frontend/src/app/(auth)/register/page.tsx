"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ShieldCheck,
  Building,
  Mail,
  Lock,
  Key,
  ArrowRight,
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  ArrowLeft,
  Sparkles,
  Bot,
  User,
} from "lucide-react";
import { APP_NAME, API_BASE_URL } from "@/lib/constants";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export default function RegisterPage() {
  const router = useRouter();

  const [orgName, setOrgName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [masterApiKey, setMasterApiKey] = useState("");
  const [aiProvider, setAiProvider] = useState("openai");

  const [showPassword, setShowPassword] = useState(false);
  const [showApiKey, setShowApiKey] = useState(false);

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSuccessMsg(null);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE_URL}/auth/admin/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          full_name: fullName,
          organization_name: orgName,
          master_api_key: masterApiKey || null,
          ai_provider: aiProvider,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Registration failed.");
      }

      setSuccessMsg("Organization & Administrator account created successfully! Initializing tenant vault...");
      localStorage.setItem("sentinel_token", data.access_token);
      localStorage.setItem("sentinel_role", data.role);
      localStorage.setItem("sentinel_email", data.email);
      localStorage.setItem("sentinel_org_name", data.organization_name);

      setTimeout(() => {
        router.push("/policies");
      }, 1200);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Network error. Please try again.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-[#030712] text-slate-100 relative overflow-hidden">
      {/* Ambient Radial Mesh Orbs */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[550px] h-[550px] bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-10 right-10 w-80 h-80 bg-violet-600/10 rounded-full blur-3xl pointer-events-none" />

      {/* Back to Home Link */}
      <div className="w-full max-w-xl mb-4 flex items-center justify-between">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to NYXATA Platform
        </Link>
        <Badge variant="outline" className="text-[10px] text-cyan-400 border-cyan-500/30 bg-cyan-500/5">
          <Sparkles className="h-2.5 w-2.5 mr-1" /> Multi-Tenant Provisioning
        </Badge>
      </div>

      <div className="w-full max-w-xl p-6 sm:p-8 rounded-2xl bg-slate-900/70 border border-slate-800/80 shadow-2xl backdrop-blur-2xl space-y-6 relative z-10">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex p-3 rounded-2xl bg-gradient-to-br from-cyan-500/20 via-blue-600/20 to-violet-600/20 text-cyan-400 mb-1 border border-cyan-500/30 shadow-glow-cyan/30">
            <ShieldCheck className="h-7 w-7 text-cyan-400" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center justify-center gap-2">
            <span>{APP_NAME}</span>
            <span className="text-xs font-mono font-normal px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
              TENANT SETUP
            </span>
          </h1>
          <p className="text-xs text-slate-400">
            Provision your enterprise organization, root compliance policies, and AI provider gateway
          </p>
        </div>

        {errorMsg && (
          <div className="flex items-start gap-2.5 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        {successMsg && (
          <div className="flex items-start gap-2.5 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs animate-in fade-in">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400 mt-0.5" />
            <span>{successMsg}</span>
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                Organization Name
              </label>
              <div className="relative">
                <Building className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type="text"
                  required
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  placeholder="Acme AI Corp"
                  className="pl-9 bg-slate-950/80 border-slate-800 text-sm focus-visible:ring-cyan-500/50"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                Admin Full Name
              </label>
              <div className="relative">
                <User className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Jane Doe"
                  className="pl-9 bg-slate-950/80 border-slate-800 text-sm focus-visible:ring-cyan-500/50"
                />
              </div>
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">
              Admin Work Email
            </label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@acme.ai"
                className="pl-9 bg-slate-950/80 border-slate-800 text-sm focus-visible:ring-cyan-500/50"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">
              Master Admin Password (min. 8 characters)
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <Input
                type={showPassword ? "text" : "password"}
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="pl-9 pr-10 bg-slate-950/80 border-slate-800 text-sm focus-visible:ring-cyan-500/50"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300 focus:outline-none"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {/* AI Provider Config */}
          <div className="space-y-2 pt-2 border-t border-slate-800/80">
            <div className="flex justify-between items-center">
              <label className="block text-xs font-medium text-slate-300 flex items-center gap-1.5">
                <Bot className="h-3.5 w-3.5 text-cyan-400" />
                Upstream Provider Key
              </label>
              <select
                value={aiProvider}
                onChange={(e) => setAiProvider(e.target.value)}
                className="bg-slate-950 text-[11px] border border-slate-800 rounded-md px-2.5 py-1 text-slate-300 focus:outline-none focus:border-cyan-500 font-mono"
              >
                <option value="openai">OpenAI (GPT-4o)</option>
                <option value="gemini">Google Gemini</option>
              </select>
            </div>
            <div className="relative">
              <Key className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <Input
                type={showApiKey ? "text" : "password"}
                value={masterApiKey}
                onChange={(e) => setMasterApiKey(e.target.value)}
                placeholder="sk-proj-... / AIza... (optional now, configure anytime)"
                className="pl-9 pr-10 bg-slate-950/80 border-slate-800 text-sm font-mono text-xs focus-visible:ring-cyan-500/50"
              />
              <button
                type="button"
                onClick={() => setShowApiKey(!showApiKey)}
                className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300 focus:outline-none"
              >
                {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            <p className="text-[11px] text-slate-500">
              Encrypted at rest with tenant-isolated AES-256 keys. Stored strictly in backend vault.
            </p>
          </div>

          <Button
            type="submit"
            variant="gradient"
            disabled={loading}
            className="w-full py-2.5 text-sm font-semibold flex items-center justify-center gap-2 mt-4"
          >
            {loading ? "Provisioning Tenant..." : "Complete Tenant Provisioning"}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <div className="text-center pt-2 border-t border-slate-800/80 text-xs text-slate-400">
          Already provisioned your tenant?{" "}
          <Link href="/login" className="text-cyan-400 hover:text-cyan-300 hover:underline font-medium">
            Sign In to Console
          </Link>
        </div>
      </div>
    </div>
  );
}
