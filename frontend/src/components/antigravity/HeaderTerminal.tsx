"use client";

import React, { useEffect, useState } from "react";
import {
  Globe2,
  Cpu,
  TrendingUp,
  Briefcase,
  AlertOctagon,
  Search,
  Volume2,
  VolumeX,
  FileText,
  Bookmark,
  MapPin,
  Clock,
  Compass,
} from "lucide-react";
import { IntelligenceSection } from "@/types/intelligence";
import { soundManager } from "@/lib/soundEffects";

interface HeaderTerminalProps {
  activeSection: IntelligenceSection;
  onSelectSection: (section: IntelligenceSection) => void;
  onOpenBriefing: () => void;
  onOpenSearch: () => void;
  onOpenHeatmap: () => void;
  onOpenWatchlist: () => void;
  watchlistCount: number;
}

export const HeaderTerminal: React.FC<HeaderTerminalProps> = ({
  activeSection,
  onSelectSection,
  onOpenBriefing,
  onOpenSearch,
  onOpenHeatmap,
  onOpenWatchlist,
  watchlistCount,
}) => {
  const [timeIst, setTimeIst] = useState<string>("");
  const [isMuted, setIsMuted] = useState<boolean>(false);

  useEffect(() => {
    const updateTime = () => {
      // Calculate IST (UTC + 5:30)
      const now = new Date();
      const istString = now.toLocaleTimeString("en-IN", {
        timeZone: "Asia/Kolkata",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: true,
      });
      const istDate = now.toLocaleDateString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "2-digit",
        month: "short",
        year: "numeric",
      });
      setTimeIst(`${istDate}, ${istString} IST`);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const toggleSound = () => {
    const nextMuted = !isMuted;
    setIsMuted(nextMuted);
    soundManager.setMuted(nextMuted);
    if (!nextMuted) soundManager.playClick();
  };

  const navItems: { id: IntelligenceSection; label: string; count?: string; icon: React.ReactNode }[] = [
    { id: "world", label: "Top 20 Worldwide News", count: "20", icon: <Globe2 className="w-4 h-4" /> },
    { id: "ai", label: "AI Field Updates", count: "Live", icon: <Cpu className="w-4 h-4" /> },
    { id: "investment", label: "Stocks & Best Investments", count: "Top Buys", icon: <Briefcase className="w-4 h-4" /> },
    { id: "financial", label: "Financial Markets", count: "Quotes", icon: <TrendingUp className="w-4 h-4" /> },
    { id: "alerts", label: "Alerts & Risks", count: "Threats", icon: <AlertOctagon className="w-4 h-4" /> },
  ];

  return (
    <header className="sticky top-0 z-40 bg-[#050811]/95 backdrop-blur-2xl border-b border-slate-800 text-slate-100 shadow-xl">
      {/* Top Simple Telemetry Row */}
      <div className="max-w-[1600px] mx-auto px-4 py-2 flex flex-wrap items-center justify-between border-b border-slate-800/80 text-xs font-mono text-slate-400 gap-2">
        <div className="flex items-center gap-4 flex-wrap">
          {/* Live IST Clock */}
          <div className="flex items-center gap-1.5 text-cyan-300 font-semibold bg-cyan-950/40 px-2 py-0.5 rounded border border-cyan-800/50">
            <Clock className="w-3.5 h-3.5 text-cyan-400" />
            <span>{timeIst || "11:46:00 PM IST"}</span>
          </div>

          <div className="flex items-center gap-2">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            <span className="text-emerald-400 font-semibold text-[11px]">FEED: LIVE & DEDUPLICATED</span>
          </div>

          <span className="hidden md:inline text-slate-500 text-[11px]">
            Ranked by Impact Significance • Sources: Reuters, Bloomberg, FT, Nature
          </span>
        </div>

        {/* Quick Tools */}
        <div className="flex items-center gap-2">
          {/* Sound Toggle */}
          <button
            onClick={toggleSound}
            className="p-1.5 rounded-lg border border-slate-800 hover:border-slate-700 bg-slate-900/80 text-slate-300 hover:text-white transition-colors"
            title={isMuted ? "Unmute Audio" : "Mute Audio"}
          >
            {isMuted ? <VolumeX className="w-3.5 h-3.5 text-slate-500" /> : <Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
          </button>

          {/* Watchlist */}
          <button
            onClick={() => {
              soundManager.playClick();
              onOpenWatchlist();
            }}
            className="flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-800 hover:border-slate-700 bg-slate-900/80 text-slate-300 hover:text-white transition-colors text-xs"
          >
            <Bookmark className="w-3.5 h-3.5 text-amber-400" />
            <span>Watchlist</span>
            {watchlistCount > 0 && (
              <span className="ml-1 px-1.5 py-0.2 rounded-full text-[10px] bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold">
                {watchlistCount}
              </span>
            )}
          </button>

          {/* Search Trigger */}
          <button
            onClick={() => {
              soundManager.playClick();
              onOpenSearch();
            }}
            className="flex items-center gap-1.5 px-3 py-1 rounded-lg border border-slate-800 hover:border-cyan-500/50 bg-slate-900/80 text-slate-300 hover:text-cyan-300 transition-colors text-xs"
          >
            <Search className="w-3.5 h-3.5 text-cyan-400" />
            <span>Search</span>
            <kbd className="hidden sm:inline-block px-1 py-0.2 text-[9px] bg-slate-800 text-slate-400 rounded border border-slate-700">
              ⌘K
            </kbd>
          </button>
        </div>
      </div>

      {/* Main Clean Navigation Bar */}
      <div className="max-w-[1600px] mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-4">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-cyan-500 via-blue-600 to-indigo-600 p-[1.5px] shadow-lg shadow-cyan-500/20">
            <div className="h-full w-full bg-[#050811] rounded-[10px] flex items-center justify-center">
              <Compass className="h-5 w-5 text-cyan-400" />
            </div>
          </div>
          <div>
            <h1 className="text-lg font-black tracking-tight text-white flex items-center gap-2">
              ANTIGRAVITY
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-400 border border-cyan-500/30 font-bold uppercase">
                INTELLIGENCE
              </span>
            </h1>
            <p className="text-[11px] text-slate-400">
              Global News, AI Field Updates & High-Conviction Investment Radar
            </p>
          </div>
        </div>

        {/* Clean Pill Navigation */}
        <nav className="flex items-center p-1 rounded-xl bg-slate-950/80 border border-slate-800 overflow-x-auto no-scrollbar">
          {navItems.map((item) => {
            const isActive = activeSection === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  soundManager.playClick();
                  onSelectSection(item.id);
                }}
                className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 shrink-0 select-none ${
                  isActive
                    ? "bg-gradient-to-r from-cyan-600/30 to-blue-600/30 text-white border border-cyan-500/40 shadow-sm shadow-cyan-500/20"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/50"
                }`}
              >
                <span className={isActive ? "text-cyan-400" : "text-slate-500"}>{item.icon}</span>
                <span>{item.label}</span>
                {item.count && (
                  <span
                    className={`text-[10px] font-mono px-1.5 py-0.2 rounded ${
                      isActive
                        ? "bg-cyan-500/20 text-cyan-300 font-bold"
                        : "bg-slate-800 text-slate-500"
                    }`}
                  >
                    {item.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Fast Trigger Buttons */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              soundManager.playChime();
              onOpenHeatmap();
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-cyan-300 hover:border-cyan-500/40 transition-colors text-xs font-medium"
          >
            <MapPin className="w-3.5 h-3.5 text-cyan-400" />
            <span>World Map</span>
          </button>

          <button
            onClick={() => {
              soundManager.playChime();
              onOpenBriefing();
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold hover:from-cyan-400 hover:to-blue-500 transition-all text-xs shadow-md shadow-cyan-500/25"
          >
            <FileText className="w-3.5 h-3.5 text-slate-950" />
            <span>Executive Memo</span>
          </button>
        </div>
      </div>
    </header>
  );
};
