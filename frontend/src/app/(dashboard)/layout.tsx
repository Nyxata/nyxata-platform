"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/layout/header";
import { Sidebar } from "@/components/layout/sidebar";
import { Shield } from "lucide-react";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const token =
        localStorage.getItem("sentinel_token") ||
        localStorage.getItem("auth_token");
      if (!token) {
        router.replace("/login");
      } else {
        setIsCheckingAuth(false);
      }
    }
  }, [router]);

  if (isCheckingAuth) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-[#030712] text-slate-100 relative overflow-hidden">
        {/* Ambient radial background glow */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />

        <div className="flex flex-col items-center gap-5 relative z-10">
          <div className="relative flex items-center justify-center">
            {/* Outer spinning ring */}
            <div className="h-16 w-16 rounded-2xl border-2 border-cyan-500/20 border-t-cyan-400 animate-spin" />
            {/* Center icon */}
            <div className="absolute p-3 bg-gradient-to-br from-cyan-500/10 to-blue-600/10 border border-cyan-500/30 rounded-xl shadow-glow-cyan">
              <Shield className="h-7 w-7 text-cyan-400" />
            </div>
          </div>
          <div className="text-center space-y-1">
            <p className="text-sm font-semibold tracking-wide text-white">NYXATA AI GATEWAY</p>
            <p className="text-xs text-slate-400 font-mono">Authenticating secure tenant boundary...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#030712] text-slate-100">
      <Header />
      <div className="flex flex-1 relative">
        <Sidebar />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 overflow-y-auto max-w-[1600px] w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
