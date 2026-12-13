"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ShieldCheck,
  Shield,
  Lock,
  UserCheck,
  Mail,
  Key,
  ArrowRight,
  AlertCircle,
  Eye,
  EyeOff,
  Sparkles,
  ArrowLeft,
} from "lucide-react";
import { APP_NAME, API_BASE_URL } from "@/lib/constants";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export default function LoginPage() {
  const router = useRouter();

  // Active Tab: "employee" or "admin"
  const [activeTab, setActiveTab] = useState<"employee" | "admin">("employee");

  // Employee State
  const [empEmail, setEmpEmail] = useState("");
  const [empApiKey, setEmpApiKey] = useState("");
  const [showEmpKey, setShowEmpKey] = useState(false);

  // Admin State
  const [adminEmail, setAdminEmail] = useState("");
  const [adminPassword, setAdminPassword] = useState("");
  const [showAdminPw, setShowAdminPw] = useState(false);

  // Form State
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleEmployeeLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE_URL}/auth/employee/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: empEmail, api_key: empApiKey }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Authentication failed. Check your personnel email and API key.");
      }

      localStorage.setItem("sentinel_token", data.access_token);
      localStorage.setItem("sentinel_role", data.role);
      localStorage.setItem("sentinel_email", data.email);
      localStorage.setItem("sentinel_org_name", data.organization_name);

      router.push("/chat");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Network error. Please try again.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleAdminLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE_URL}/auth/admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: adminEmail, password: adminPassword }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Admin authentication failed.");
      }

      localStorage.setItem("sentinel_token", data.access_token);
      localStorage.setItem("sentinel_role", data.role);
      localStorage.setItem("sentinel_email", data.email);
      localStorage.setItem("sentinel_org_name", data.organization_name);

      router.push("/policies");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Network error. Please try again.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-[#030712] text-slate-100 relative overflow-hidden">
      {/* Background Glow */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-10 left-10 w-72 h-72 bg-violet-600/10 rounded-full blur-3xl pointer-events-none" />

      {/* Back to Home Link */}
      <div className="w-full max-w-md mb-4 flex items-center justify-between">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-cyan-400 transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to NYXATA Platform
        </Link>
        <Badge variant="outline" className="text-[10px] text-slate-400 border-slate-800">
          Secure Tenant Auth
        </Badge>
      </div>

      <div className="w-full max-w-md p-6 sm:p-8 rounded-2xl bg-slate-900/70 border border-slate-800/80 shadow-2xl backdrop-blur-2xl space-y-6 relative z-10">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex p-3 rounded-2xl bg-gradient-to-br from-cyan-500/20 via-blue-600/20 to-violet-600/20 text-cyan-400 mb-1 border border-cyan-500/30 shadow-glow-cyan/30">
            <ShieldCheck className="h-7 w-7 text-cyan-400" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center justify-center gap-2">
            <span>NYXATA</span>
            <span className="text-xs font-mono font-normal px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
              GATEWAY
            </span>
          </h1>
          <p className="text-xs text-slate-400">
            Enterprise Generative AI Firewall &amp; Data Loss Prevention
          </p>
        </div>

        {/* Tab Selection */}
        <div className="grid grid-cols-2 p-1 bg-slate-950 border border-slate-800/80 rounded-xl text-xs font-semibold">
          <button
            type="button"
            onClick={() => {
              setActiveTab("employee");
              setErrorMsg(null);
            }}
            className={`flex items-center justify-center gap-2 py-2 rounded-lg transition-all ${
              activeTab === "employee"
                ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <UserCheck className="h-4 w-4" />
            Employee Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveTab("admin");
              setErrorMsg(null);
            }}
            className={`flex items-center justify-center gap-2 py-2 rounded-lg transition-all ${
              activeTab === "admin"
                ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Lock className="h-4 w-4" />
            Admin Console
          </button>
        </div>

        {/* Error Alert */}
        {errorMsg && (
          <div className="flex items-start gap-2.5 p-3 rounded-lg bg-rose-950/40 border border-rose-800/60 text-rose-300 text-xs">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
            <div className="flex-1">{errorMsg}</div>
          </div>
        )}

        {/* Employee Form */}
        {activeTab === "employee" ? (
          <form onSubmit={handleEmployeeLogin} className="space-y-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                Work Email Address
              </label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type="email"
                  required
                  value={empEmail}
                  onChange={(e) => setEmpEmail(e.target.value)}
                  placeholder="employee@organization.com"
                  className="pl-9 text-xs"
                />
              </div>
              <p className="text-[11px] text-slate-500">
                Must be an authorized member in your company&apos;s personnel roster.
              </p>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                AI API Key (Matching Admin&apos;s Master Key)
              </label>
              <div className="relative">
                <Key className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type={showEmpKey ? "text" : "password"}
                  required
                  value={empApiKey}
                  onChange={(e) => setEmpApiKey(e.target.value)}
                  placeholder="sk-proj-... / AIza... / Enterprise Key"
                  className="pl-9 pr-9 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => setShowEmpKey(!showEmpKey)}
                  className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                >
                  {showEmpKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <p className="text-[11px] text-slate-500">
                Enables instant validation against your organization&apos;s active credentials.
              </p>
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full text-xs font-semibold shadow-glow-cyan h-10 mt-2"
            >
              {loading ? "Authenticating Gateway..." : "Access AI Prompt Sandbox"}
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </form>
        ) : (
          /* Admin Form */
          <form onSubmit={handleAdminLogin} className="space-y-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                Admin Work Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type="email"
                  required
                  value={adminEmail}
                  onChange={(e) => setAdminEmail(e.target.value)}
                  placeholder="admin@organization.com"
                  className="pl-9 text-xs"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">
                Admin Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <Input
                  type={showAdminPw ? "text" : "password"}
                  required
                  value={adminPassword}
                  onChange={(e) => setAdminPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="pl-9 pr-9 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => setShowAdminPw(!showAdminPw)}
                  className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                >
                  {showAdminPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading}
              className="w-full text-xs font-semibold shadow-glow-cyan h-10 mt-2"
            >
              {loading ? "Verifying Credentials..." : "Sign In to Admin Console"}
              <ArrowRight className="h-4 w-4 ml-2" />
            </Button>
          </form>
        )}

        {/* Footer Registration Link */}
        <div className="text-center pt-3 border-t border-slate-800/80 text-xs text-slate-400">
          Need to deploy a new organization?{" "}
          <Link href="/register" className="text-cyan-400 hover:text-cyan-300 font-semibold transition-colors">
            Register Admin Console
          </Link>
        </div>
      </div>
    </div>
  );
}
