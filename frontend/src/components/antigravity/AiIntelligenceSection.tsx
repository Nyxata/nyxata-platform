"use client";

import React, { useState } from "react";
import { IntelligenceItem } from "@/types/intelligence";
import {
  Cpu,
  Sparkles,
  ArrowUpRight,
  TrendingUp,
  Bookmark,
  CheckCircle2,
  AlertTriangle,
  Lightbulb,
  ChevronDown,
  ChevronUp,
  Flame,
  Zap,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface AiIntelligenceSectionProps {
  items: IntelligenceItem[];
  onSelectItem: (item: IntelligenceItem) => void;
  onToggleWatchlist: (item: IntelligenceItem) => void;
  isWatchlisted: (id: string) => boolean;
}

export const AiIntelligenceSection: React.FC<AiIntelligenceSectionProps> = ({
  items,
  onSelectItem,
  onToggleWatchlist,
  isWatchlisted,
}) => {
  const [selectedField, setSelectedField] = useState<string>("All Fields");

  const fields = [
    "All Fields",
    "Frontier Models & Reasoning",
    "AI Chips & Hardware",
    "AI Energy & Nuclear Power",
    "Autonomous Coding & Agents",
    "Regulations & Governance",
    "Open Source vs Closed",
  ];

  const filteredItems = items.filter((item) => {
    if (selectedField === "All Fields") return true;
    return item.category.toLowerCase().includes(selectedField.toLowerCase());
  });

  return (
    <div className="space-y-5 max-w-[1500px] mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
              <Cpu className="w-5 h-5" />
            </span>
            <h2 className="text-xl font-bold tracking-tight text-white">
              AI Field Updates: What Is Currently Happening
            </h2>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 font-bold">
              ACTIVE FIELD DISPATCHES
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time breakthroughs across reasoning models, advanced AI hardware, nuclear power deals, coding agents, and frontier governance.
          </p>
        </div>

        {/* Field Selector Tabs */}
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          {fields.map((field) => (
            <button
              key={field}
              onClick={() => {
                soundManager.playClick();
                setSelectedField(field);
              }}
              className={`px-3 py-1 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                selectedField === field
                  ? "bg-indigo-500/20 text-indigo-200 border border-indigo-500/40 font-bold"
                  : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
              }`}
            >
              {field}
            </button>
          ))}
        </div>
      </div>

      {/* Field Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filteredItems.map((item) => {
          const watchlisted = isWatchlisted(item.id);

          return (
            <div
              key={item.id}
              className="bg-[#080d1e]/85 hover:bg-[#0b122c] border border-slate-800 hover:border-indigo-500/40 rounded-xl p-5 transition-all duration-200 shadow-md backdrop-blur-xl flex flex-col justify-between group"
            >
              <div>
                {/* Field Badge & Impact */}
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-mono font-semibold px-2.5 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                    {item.category}
                  </span>

                  <div className="flex items-center gap-2">
                    <div className="flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-950/40 border border-indigo-800/40 text-indigo-300 text-xs font-mono font-bold">
                      <Flame className="w-3 h-3 text-indigo-400" />
                      <span>Impact: {item.impactScore}/100</span>
                    </div>

                    <button
                      onClick={() => {
                        soundManager.playClick();
                        onToggleWatchlist(item);
                      }}
                      className={`p-1.5 rounded-lg border transition-colors ${
                        watchlisted
                          ? "bg-amber-500/20 border-amber-500 text-amber-300"
                          : "border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white"
                      }`}
                      title={watchlisted ? "Remove from Watchlist" : "Save to Watchlist"}
                    >
                      <Bookmark className={`w-3.5 h-3.5 ${watchlisted ? "fill-amber-400" : ""}`} />
                    </button>
                  </div>
                </div>

                {/* Headline */}
                <h3
                  onClick={() => {
                    soundManager.playClick();
                    onSelectItem(item);
                  }}
                  className="text-base font-bold text-white hover:text-indigo-300 cursor-pointer transition-colors leading-snug group-hover:underline mb-1.5"
                >
                  {item.title}
                </h3>
                {item.subtitle && (
                  <p className="text-xs text-slate-400 mb-3">{item.subtitle}</p>
                )}

                {/* What is currently happening bullets */}
                <div className="space-y-2 mb-4 text-xs text-slate-300 bg-slate-950/60 p-3.5 rounded-lg border border-slate-800/80">
                  <div className="text-[11px] font-bold text-indigo-300 uppercase tracking-wider font-mono flex items-center gap-1.5 mb-1.5">
                    <Zap className="w-3.5 h-3.5 text-indigo-400" />
                    <span>Current Field Status:</span>
                  </div>
                  {item.summary.map((bullet, idx) => (
                    <div key={idx} className="flex items-start gap-2">
                      <span className="text-indigo-400 font-bold shrink-0 mt-0.5">▪</span>
                      <span className="leading-relaxed">{bullet}</span>
                    </div>
                  ))}
                </div>

                {/* Key Actors Chips */}
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {item.keyActors.map((actor, idx) => (
                    <span
                      key={idx}
                      className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800"
                    >
                      {actor}
                    </span>
                  ))}
                </div>
              </div>

              {/* Card Footer */}
              <div className="pt-3 border-t border-slate-800/60 flex items-center justify-between text-[11px] font-mono text-slate-400">
                <span className="text-emerald-400 flex items-center gap-1 font-semibold">
                  <CheckCircle2 className="w-3 h-3" />
                  {item.sourceCredibility.primarySource}
                </span>

                <button
                  onClick={() => {
                    soundManager.playClick();
                    onSelectItem(item);
                  }}
                  className="text-indigo-300 hover:text-white font-semibold flex items-center gap-1 transition-colors"
                >
                  <span>View Details</span>
                  <ArrowUpRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
