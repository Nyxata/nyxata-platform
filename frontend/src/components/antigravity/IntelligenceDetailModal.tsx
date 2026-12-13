"use client";

import React from "react";
import { IntelligenceItem } from "@/types/intelligence";
import {
  X,
  Flame,
  CheckCircle2,
  TrendingUp,
  AlertTriangle,
  Lightbulb,
  ExternalLink,
  Layers,
  Building,
  Bookmark,
  Share2,
  Calendar,
  Globe2,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface IntelligenceDetailModalProps {
  item: IntelligenceItem | null;
  onClose: () => void;
  onToggleWatchlist: (item: IntelligenceItem) => void;
  isWatchlisted: boolean;
}

export const IntelligenceDetailModal: React.FC<IntelligenceDetailModalProps> = ({
  item,
  onClose,
  onToggleWatchlist,
  isWatchlisted,
}) => {
  if (!item) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-end bg-slate-950/80 backdrop-blur-md animate-fadeIn">
      {/* Click outside to close */}
      <div className="absolute inset-0" onClick={onClose} />

      {/* Slide-over Drawer */}
      <div className="relative w-full max-w-2xl h-full bg-[#070b16] border-l border-cyan-500/30 shadow-2xl flex flex-col z-10 overflow-hidden">
        {/* Drawer Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-[#080d1e]/90">
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 font-bold uppercase">
              {item.category}
            </span>
            <span className="text-xs font-mono text-slate-400">
              Rank #{item.significanceRank} • Impact {item.impactScore}/100
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                soundManager.playClick();
                onToggleWatchlist(item);
              }}
              className={`p-2 rounded-lg border transition-colors ${
                isWatchlisted
                  ? "bg-amber-500/20 border-amber-500 text-amber-300"
                  : "border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white"
              }`}
            >
              <Bookmark className={`w-4 h-4 ${isWatchlisted ? "fill-amber-400" : ""}`} />
            </button>

            <button
              onClick={() => {
                soundManager.playClick();
                onClose();
              }}
              className="p-2 rounded-lg border border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Drawer Scrollable Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Title & Metadata */}
          <div>
            <h2 className="text-xl font-bold text-white leading-snug mb-1">
              {item.title}
            </h2>
            {item.subtitle && (
              <p className="text-sm text-slate-400 mb-3">{item.subtitle}</p>
            )}

            <div className="flex flex-wrap items-center gap-3 text-xs font-mono text-slate-400 pt-2 border-t border-slate-800/80">
              <span>Region: <strong className="text-slate-200">{item.region}</strong></span>
              <span>•</span>
              <span>Timestamp: <strong className="text-slate-200">{item.timestamp}</strong></span>
              <span>•</span>
              <span className="text-emerald-400 font-semibold">{item.sourceCredibility.tier}</span>
            </div>
          </div>

          {/* Multi-Factor Significance Breakdown */}
          <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 font-mono text-xs">
            <div className="text-slate-300 font-bold mb-3 flex items-center justify-between">
              <span>SIGNIFICANCE FACTOR DECOMPOSITION:</span>
              <span className="text-cyan-400 font-bold">{item.impactScore}/100</span>
            </div>

            <div className="space-y-2.5">
              <div>
                <div className="flex justify-between text-slate-400 text-[11px] mb-1">
                  <span>Geopolitical & Sovereign Weight:</span>
                  <span className="text-white font-bold">{item.impactBreakdown.geopolitical} / 25</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-cyan-500 h-full rounded-full"
                    style={{ width: `${(item.impactBreakdown.geopolitical / 25) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-slate-400 text-[11px] mb-1">
                  <span>Macroeconomic & Capital Magnitude:</span>
                  <span className="text-white font-bold">{item.impactBreakdown.economic} / 25</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-blue-500 h-full rounded-full"
                    style={{ width: `${(item.impactBreakdown.economic / 25) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-slate-400 text-[11px] mb-1">
                  <span>Technological Disruption Horizon:</span>
                  <span className="text-white font-bold">{item.impactBreakdown.techHorizon} / 20</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-indigo-500 h-full rounded-full"
                    style={{ width: `${(item.impactBreakdown.techHorizon / 20) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-slate-400 text-[11px] mb-1">
                  <span>Source Credibility & Corroboration:</span>
                  <span className="text-white font-bold">{item.impactBreakdown.credibility} / 15</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-emerald-500 h-full rounded-full"
                    style={{ width: `${(item.impactBreakdown.credibility / 15) * 100}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-slate-400 text-[11px] mb-1">
                  <span>Systemic Risk & Cascading Velocity:</span>
                  <span className="text-white font-bold">{item.impactBreakdown.velocity} / 15</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-amber-500 h-full rounded-full"
                    style={{ width: `${(item.impactBreakdown.velocity / 15) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Executive Summary */}
          <div>
            <h4 className="text-xs font-mono font-bold text-slate-300 uppercase tracking-wider mb-2">
              Executive Summary
            </h4>
            <div className="space-y-2 text-xs text-slate-200">
              {item.summary.map((point, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <span className="text-cyan-400 font-bold shrink-0">▪</span>
                  <span className="leading-relaxed">{point}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Actionable Directives */}
          <div className="p-4 rounded-xl bg-cyan-950/20 border border-cyan-500/30 text-xs">
            <h4 className="font-bold text-cyan-300 font-mono flex items-center gap-1.5 mb-2.5">
              <CheckCircle2 className="w-4 h-4 text-cyan-400" />
              <span>Mandated Strategic Directives</span>
            </h4>
            <div className="space-y-2 text-slate-200 font-sans">
              {item.actionableInsights.map((action, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <span className="text-cyan-400 font-bold font-mono">0{idx + 1}.</span>
                  <span>{action}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Risks & Opportunities Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            {/* Risks */}
            <div className="p-4 rounded-xl bg-rose-950/20 border border-rose-500/30">
              <h4 className="font-bold text-rose-300 font-mono flex items-center gap-1.5 mb-2">
                <AlertTriangle className="w-4 h-4 text-rose-400" />
                <span>Identified Downside Vectors</span>
              </h4>
              <ul className="space-y-1.5 text-slate-300 text-[11px]">
                {item.risks.map((risk, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="text-rose-400">⚠</span>
                    <span>{risk}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Opportunities */}
            <div className="p-4 rounded-xl bg-emerald-950/20 border border-emerald-500/30">
              <h4 className="font-bold text-emerald-300 font-mono flex items-center gap-1.5 mb-2">
                <Lightbulb className="w-4 h-4 text-emerald-400" />
                <span>Strategic Alpha Opportunities</span>
              </h4>
              <ul className="space-y-1.5 text-slate-300 text-[11px]">
                {item.opportunities.map((opp, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="text-emerald-400">✦</span>
                    <span>{opp}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Corroborating Wires Cluster (Deduplication evidence) */}
          <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs font-mono">
            <div className="flex items-center justify-between text-slate-300 font-bold mb-2">
              <div className="flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-cyan-400" />
                <span>CROSS-WIRE CORROBORATION CLUSTER:</span>
              </div>
              <span className="text-emerald-400">{item.rawDeduplicatedCount} duplicates consolidated</span>
            </div>

            <div className="space-y-2 mt-3">
              {item.sourceCredibility.corroboratingSources.map((wire, idx) => (
                <div
                  key={idx}
                  className="p-2.5 rounded bg-slate-900 border border-slate-800 flex items-start justify-between gap-3"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-cyan-400 font-bold">{wire.name}</span>
                      <span className="text-slate-500 text-[10px]">{wire.timestamp}</span>
                    </div>
                    <div className="text-slate-300 text-[11px] font-sans mt-0.5">{wire.headline}</div>
                  </div>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 shrink-0">
                    {wire.reliabilityScore}% verified
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Affected Sectors & Key Actors */}
          <div className="space-y-3 font-mono text-xs">
            <div>
              <span className="text-slate-400 block mb-1.5">KEY ACTORS & INSTITUTIONS:</span>
              <div className="flex flex-wrap gap-1.5">
                {item.keyActors.map((actor, idx) => (
                  <span
                    key={idx}
                    className="px-2 py-0.5 rounded bg-slate-900 text-slate-200 border border-slate-800"
                  >
                    {actor}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <span className="text-slate-400 block mb-1.5">AFFECTED ECONOMIC SECTORS:</span>
              <div className="flex flex-wrap gap-1.5">
                {item.affectedSectors.map((sector, idx) => (
                  <span
                    key={idx}
                    className="px-2 py-0.5 rounded bg-cyan-950/40 text-cyan-300 border border-cyan-800/40"
                  >
                    {sector}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
