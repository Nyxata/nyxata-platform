"use client";

import React, { useState } from "react";
import { IntelligenceItem } from "@/types/intelligence";
import {
  Globe2,
  ArrowUpRight,
  TrendingUp,
  Bookmark,
  CheckCircle2,
  AlertTriangle,
  Lightbulb,
  ChevronDown,
  ChevronUp,
  Flame,
  Filter,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface WorldIntelligenceSectionProps {
  items: IntelligenceItem[];
  onSelectItem: (item: IntelligenceItem) => void;
  onToggleWatchlist: (item: IntelligenceItem) => void;
  isWatchlisted: (id: string) => boolean;
}

export const WorldIntelligenceSection: React.FC<WorldIntelligenceSectionProps> = ({
  items,
  onSelectItem,
  onToggleWatchlist,
  isWatchlisted,
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const categories = [
    "All",
    "Semiconductors",
    "Maritime Trade",
    "Energy & Currency",
    "Power Grid",
    "Critical Minerals",
    "Space Infrastructure",
    "Geopolitics",
    "Nuclear Energy",
  ];

  const filteredItems = items.filter((item) => {
    if (selectedCategory === "All") return true;
    return item.category.toLowerCase().includes(selectedCategory.toLowerCase());
  });

  const toggleExpand = (id: string) => {
    soundManager.playClick();
    setExpandedId(expandedId === id ? null : id);
  };

  return (
    <div className="space-y-5 max-w-[1500px] mx-auto">
      {/* Simple Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
              <Globe2 className="w-5 h-5" />
            </span>
            <h2 className="text-xl font-bold tracking-tight text-white">
              Top 20 Worldwide News & Strategic Events
            </h2>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 font-bold">
              RANKED BY SYSTEMIC IMPACT
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Synthesized across 38 global news wires (Reuters, Bloomberg, FT, AP, Nikkei). Deduplicated and ordered by real-world consequence.
          </p>
        </div>

        {/* Quick Category Filters */}
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => {
                soundManager.playClick();
                setSelectedCategory(cat);
              }}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                selectedCategory === cat
                  ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-bold"
                  : "bg-slate-900/60 text-slate-400 hover:text-white border border-slate-800"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Simple, Readable 20 News Cards List */}
      <div className="space-y-3.5">
        {filteredItems.map((item) => {
          const watchlisted = isWatchlisted(item.id);
          const isExpanded = expandedId === item.id;

          return (
            <div
              key={item.id}
              className="bg-[#080d1a]/85 hover:bg-[#0b1224] border border-slate-800/90 hover:border-cyan-500/40 rounded-xl p-4 sm:p-5 transition-all duration-200 shadow-md backdrop-blur-xl group"
            >
              {/* Top Row: Rank Badge, Category, Impact Pill, Trend, and Watchlist */}
              <div className="flex flex-wrap items-center justify-between gap-2.5 mb-2.5">
                <div className="flex items-center gap-2 flex-wrap">
                  {/* Rank Badge */}
                  <span className="flex items-center justify-center w-7 h-7 rounded-lg bg-slate-900 border border-cyan-500/30 text-cyan-400 font-mono font-bold text-xs">
                    #{item.significanceRank}
                  </span>

                  <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-800 text-cyan-300 border border-slate-700">
                    {item.category}
                  </span>

                  <span className="text-[11px] font-mono text-slate-400">
                    {item.region} • {item.timestamp}
                  </span>
                </div>

                <div className="flex items-center gap-2.5">
                  {/* Impact Score */}
                  <div className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-lg bg-cyan-950/40 border border-cyan-500/30 text-cyan-300 font-mono text-xs font-bold">
                    <Flame className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Impact: {item.impactScore}/100</span>
                  </div>

                  {/* Bookmark Button */}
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

              {/* Title & Subtitle */}
              <div className="mb-2.5">
                <h3
                  onClick={() => {
                    soundManager.playClick();
                    onSelectItem(item);
                  }}
                  className="text-base sm:text-lg font-bold text-white hover:text-cyan-300 cursor-pointer transition-colors leading-snug group-hover:underline flex items-center gap-2"
                >
                  <span>{item.title}</span>
                  <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-cyan-400 shrink-0" />
                </h3>
                {item.subtitle && (
                  <p className="text-xs text-slate-400 mt-0.5">{item.subtitle}</p>
                )}
              </div>

              {/* Clean Bullet Summary (High Signal) */}
              <div className="space-y-1.5 mb-3 text-xs text-slate-300">
                {item.summary.map((bullet, idx) => (
                  <div key={idx} className="flex items-start gap-2">
                    <span className="text-cyan-400 font-bold shrink-0 mt-0.5">▪</span>
                    <span className="leading-relaxed">{bullet}</span>
                  </div>
                ))}
              </div>

              {/* Expandable Notion-style Action / Risk Callout */}
              {isExpanded && (
                <div className="space-y-2 pt-3 border-t border-slate-800/80 mb-3 animate-fadeIn text-xs">
                  {/* Actionable takeaway */}
                  <div className="p-3 rounded-lg bg-cyan-950/20 border border-cyan-500/20">
                    <div className="flex items-center gap-1.5 font-bold text-cyan-300 mb-1 text-[11px]">
                      <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                      <span>Actionable Takeaway for Decision Makers:</span>
                    </div>
                    <p className="text-slate-300 leading-relaxed text-[11px]">
                      {item.actionableInsights[0]}
                    </p>
                  </div>

                  {/* Primary downside risk & opportunity */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
                    <div className="p-2.5 rounded-lg bg-rose-950/20 border border-rose-500/20 text-slate-300">
                      <span className="text-rose-400 font-bold block mb-0.5">Primary Risk:</span>
                      <span>{item.risks[0]}</span>
                    </div>
                    <div className="p-2.5 rounded-lg bg-emerald-950/20 border border-emerald-500/20 text-slate-300">
                      <span className="text-emerald-400 font-bold block mb-0.5">Strategic Opportunity:</span>
                      <span>{item.opportunities[0]}</span>
                    </div>
                  </div>
                </div>
              )}

              {/* Footer: Source Credibility & Drill Down */}
              <div className="pt-2.5 border-t border-slate-800/60 flex items-center justify-between text-[11px] font-mono text-slate-400">
                <div className="flex items-center gap-2">
                  <span className="text-emerald-400 flex items-center gap-1 font-semibold">
                    <CheckCircle2 className="w-3 h-3" />
                    {item.sourceCredibility.primarySource}
                  </span>
                  <span>•</span>
                  <span>+{item.sourceCredibility.corroboratingCount} wires</span>
                  <span>•</span>
                  <span>{item.rawDeduplicatedCount} duplicates merged</span>
                </div>

                <div className="flex items-center gap-3">
                  <button
                    onClick={() => toggleExpand(item.id)}
                    className="flex items-center gap-1 text-slate-400 hover:text-white transition-colors"
                  >
                    <span>{isExpanded ? "Hide Details" : "Key Takeaways"}</span>
                    {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                  </button>

                  <button
                    onClick={() => {
                      soundManager.playClick();
                      onSelectItem(item);
                    }}
                    className="text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1"
                  >
                    <span>Full Analysis</span>
                    <ArrowUpRight className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
