"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  ShieldCheck,
  AlertTriangle,
  Settings,
  Shield,
  Radio,
  Bot,
  Activity,
  Cpu,
  Layers,
  Sparkles,
  Lock,
} from "lucide-react";
import { NAVIGATION_LINKS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

const ICONS: Record<string, React.ReactNode> = {
  Overview: <LayoutDashboard className="h-4 w-4" />,
  "AI Sandbox": <Bot className="h-4 w-4" />,
  Policies: <ShieldCheck className="h-4 w-4" />,
  "Security Events": <AlertTriangle className="h-4 w-4" />,
  Settings: <Settings className="h-4 w-4" />,
};

export const Sidebar: React.FC = () => {
  const pathname = usePathname();
  const [role, setRole] = React.useState<string>("admin");

  React.useEffect(() => {
    if (typeof window !== "undefined") {
      const storedRole = localStorage.getItem("sentinel_role");
      if (storedRole) setRole(storedRole);
    }
  }, []);

  const visibleLinks = NAVIGATION_LINKS.filter((link) => {
    if (role === "admin") return true;
    // Employees access AI Sandbox and their Personal Dashboard
    return link.href === "/chat" || link.href === "/dashboard";
  });

  return (
    <aside className="w-64 border-r border-slate-800/80 bg-slate-950/60 backdrop-blur-2xl p-4 flex flex-col justify-between shrink-0 min-h-[calc(100vh-4rem)]">
      <div className="space-y-6">
        <div>
          <div className="flex items-center justify-between px-3 py-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
            <span className="flex items-center gap-1.5">
              <Shield className="h-3 w-3 text-cyan-400" />
              {role === "admin" ? "Defense Matrix" : "Workspace"}
            </span>
            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
              {role === "admin" ? "ADMIN" : "USER"}
            </span>
          </div>

          <nav className="space-y-1 mt-2">
            {visibleLinks.map((link) => {
              const isActive =
                pathname === link.href ||
                (link.href !== "/dashboard" && pathname.startsWith(link.href));
              const label =
                role !== "admin" && link.name === "Overview"
                  ? "Employee Dashboard"
                  : link.name;

              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={cn(
                    "group relative flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-medium transition-all duration-200",
                    isActive
                      ? "bg-gradient-to-r from-cyan-500/15 via-blue-500/10 to-transparent text-cyan-300 font-semibold border-l-2 border-cyan-400 shadow-sm"
                      : "text-slate-400 hover:text-slate-100 hover:bg-slate-900/60"
                  )}
                >
                  <div className="flex items-center gap-2.5">
                    <span
                      className={cn(
                        "transition-colors",
                        isActive ? "text-cyan-400" : "text-slate-500 group-hover:text-cyan-400"
                      )}
                    >
                      {ICONS[link.name]}
                    </span>
                    <span>{label}</span>
                  </div>

                  {link.name === "Security Events" && (
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75" />
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500" />
                    </span>
                  )}
                  {link.name === "AI Sandbox" && !isActive && (
                    <Badge variant="outline" className="text-[9px] px-1.5 py-0 border-cyan-500/30 text-cyan-400 bg-cyan-500/5">
                      Live
                    </Badge>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Engine Guardrail Telemetry Widget */}
        <div className="rounded-xl p-3 bg-gradient-to-b from-slate-900/90 to-slate-950/90 border border-slate-800/80 shadow-md space-y-2.5">
          <div className="flex items-center justify-between text-xs">
            <span className="flex items-center gap-1.5 font-medium text-slate-300">
              <Radio className="h-3 w-3 text-emerald-400 animate-pulse" />
              Firewall Pipeline
            </span>
            <span className="text-[10px] font-mono text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20">
              PASS-THRU OK
            </span>
          </div>

          <div className="space-y-1 text-[11px] text-slate-400">
            <div className="flex justify-between items-center text-[10px]">
              <span>Threat Defense:</span>
              <span className="text-slate-200 font-mono">Heuristic + Semantic</span>
            </div>
            <div className="flex justify-between items-center text-[10px]">
              <span>Avg Latency:</span>
              <span className="text-cyan-400 font-mono font-medium">0.8 ms</span>
            </div>
          </div>

          <div className="w-full bg-slate-800 h-1 rounded-full overflow-hidden">
            <div className="bg-gradient-to-r from-cyan-500 to-emerald-400 h-full w-[96%]" />
          </div>
        </div>
      </div>

      {/* Footer Branding */}
      <div className="border-t border-slate-800/80 pt-4 space-y-1">
        <div className="flex items-center justify-between text-xs font-semibold text-white">
          <span className="flex items-center gap-1.5">
            <Lock className="h-3 w-3 text-cyan-400" />
            NYXATA Core
          </span>
          <span className="text-[10px] font-mono text-slate-500">v2.4.0</span>
        </div>
        <p className="text-[10px] text-slate-500">Zero-Trust LLM Defense Platform</p>
      </div>
    </aside>
  );
};
