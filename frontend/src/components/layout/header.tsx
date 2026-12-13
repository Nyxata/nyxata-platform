"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ShieldAlert,
  Shield,
  UserCheck,
  LogOut,
  Building,
  Bot,
  Zap,
  Radio,
  Sparkles,
} from "lucide-react";
import { APP_NAME } from "@/lib/constants";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export const Header: React.FC = () => {
  const router = useRouter();
  const [email, setEmail] = useState<string>("user@organization.com");
  const [role, setRole] = useState<string>("member");
  const [orgName, setOrgName] = useState<string>("Enterprise Tenant");

  useEffect(() => {
    if (typeof window !== "undefined") {
      const storedEmail = localStorage.getItem("sentinel_email");
      const storedRole = localStorage.getItem("sentinel_role");
      const storedOrg = localStorage.getItem("sentinel_org_name");
      if (storedEmail) setEmail(storedEmail);
      if (storedRole) setRole(storedRole);
      if (storedOrg) setOrgName(storedOrg);
    }
  }, []);

  const handleSignOut = () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("sentinel_token");
      localStorage.removeItem("auth_token");
      localStorage.removeItem("sentinel_role");
      localStorage.removeItem("sentinel_email");
      localStorage.removeItem("sentinel_org_name");
      router.push("/login");
    }
  };

  const userInitial = (email || "U")[0].toUpperCase();

  return (
    <header className="h-16 border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-xl sticky top-0 z-40 px-4 sm:px-6 flex items-center justify-between">
      {/* Brand & Telemetry */}
      <div className="flex items-center gap-3 sm:gap-6">
        <Link href="/dashboard" className="flex items-center gap-2.5 group">
          <div className="relative flex items-center justify-center h-9 w-9 rounded-xl bg-gradient-to-br from-cyan-500 via-blue-600 to-violet-600 p-0.5 shadow-md shadow-cyan-950/50 group-hover:shadow-cyan-500/30 transition-all duration-300">
            <div className="h-full w-full bg-[#030712] rounded-[10px] flex items-center justify-center">
              <Shield className="h-4 w-4 text-cyan-400 group-hover:scale-110 transition-transform duration-300" />
            </div>
            <div className="absolute inset-0 rounded-xl bg-cyan-400/20 blur-sm group-hover:blur-md transition-all pointer-events-none" />
          </div>
          <div className="flex flex-col">
            <div className="flex items-center gap-1.5">
              <span className="font-extrabold text-base tracking-tight text-white group-hover:text-cyan-200 transition-colors">
                NYXATA
              </span>
              <span className="text-[10px] font-mono px-1 py-0.2 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 uppercase tracking-wider font-semibold">
                AI GATEWAY
              </span>
            </div>
            <span className="text-[10px] text-slate-400 tracking-wider font-medium hidden sm:block">
              Autonomous LLM Firewall
            </span>
          </div>
        </Link>

        {/* Live Engine Status Pill */}
        <div className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded-full bg-slate-900/90 border border-slate-800 text-[11px] text-slate-300">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
          </span>
          <span className="font-medium">Guardrails Active</span>
          <span className="text-slate-600">•</span>
          <span className="text-slate-400 font-mono text-[10px]">0.9ms</span>
        </div>

        {/* Tenant Indicator */}
        <Badge
          variant="outline"
          className="hidden lg:inline-flex items-center gap-1.5 text-[11px] font-normal border-slate-800 bg-slate-900/40 text-slate-300"
        >
          <Building className="h-3 w-3 text-cyan-400" />
          Tenant: <span className="text-white font-medium ml-0.5">{orgName}</span>
        </Badge>
      </div>

      {/* Action Controls & Profile */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Sandbox Quick Link */}
        <Button
          variant="cyber"
          size="sm"
          asChild
          className="text-xs h-8 px-3"
        >
          <Link href="/chat" className="flex items-center gap-1.5">
            <Bot className="h-3.5 w-3.5 text-cyan-400" />
            <span className="hidden sm:inline">AI Sandbox</span>
            <span className="sm:hidden">Sandbox</span>
          </Link>
        </Button>

        {/* User Card & Sign Out */}
        <div className="flex items-center gap-2.5 pl-2 sm:pl-3 border-l border-slate-800">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-cyan-500/20 to-blue-600/20 border border-cyan-500/30 flex items-center justify-center text-cyan-300 text-xs font-bold shadow-inner">
            {userInitial}
          </div>
          <div className="hidden xl:block text-left text-xs leading-tight">
            <div className="flex items-center gap-1.5">
              <span className="font-semibold text-white capitalize">
                {role === "admin" ? "Org Admin" : "Employee"}
              </span>
              <span className={`h-1.5 w-1.5 rounded-full ${role === "admin" ? "bg-cyan-400" : "bg-blue-400"}`} />
            </div>
            <p className="text-[10px] text-slate-400 max-w-[130px] truncate font-mono mt-0.5">
              {email}
            </p>
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={handleSignOut}
            className="text-slate-400 hover:text-rose-400 hover:bg-rose-950/30 text-xs h-8 px-2 flex items-center gap-1 rounded-lg transition-colors"
            title="Sign Out of NYXATA"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span className="hidden md:inline">Sign Out</span>
          </Button>
        </div>
      </div>
    </header>
  );
};
