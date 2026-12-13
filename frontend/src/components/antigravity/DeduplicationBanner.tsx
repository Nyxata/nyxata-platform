"use client";

import React, { useState } from "react";
import { Filter, Sparkles, Layers, ShieldCheck, ChevronDown, ChevronUp, Info, Zap } from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface DeduplicationBannerProps {
  minImpact: number;
  onMinImpactChange: (val: number) => void;
  selectedRegion: string;
  onRegionChange: (val: string) => void;
}

export const DeduplicationBanner: React.FC<DeduplicationBannerProps> = ({
  minImpact,
  onMinImpactChange,
  selectedRegion,
  onRegionChange,
}) => {
  const [isExpanded, setIsExpanded] = useState<boolean>(false);

  return (
    <div className="bg-[#080d1a]/85 border border-slate-800/80 rounded-xl p-3.5 text-slate-200 mb-6 backdrop-blur-xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        {/* Pipeline Summary */}
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 shrink-0">
            <Layers className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-semibold text-white text-xs sm:text-sm">
                Antigravity Intelligence Ingestion & Deduplication
              </span>
              <span className="text-[10px] font-mono px-2 py-0.2 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-bold">
                87.9% DUPLICATES FILTERED
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Aggregated across 38 global wires. Stories clustered into single cohesive briefs and ordered by impact significance.
            </p>
          </div>
        </div>

        {/* Filter Controls Row */}
        <div className="flex items-center gap-2.5 flex-wrap">
          {/* Region Filter */}
          <div className="flex items-center gap-1.5 text-xs font-mono bg-slate-900 px-2.5 py-1 rounded-lg border border-slate-800">
            <span className="text-slate-500">REGION:</span>
            <select
              value={selectedRegion}
              onChange={(e) => {
                soundManager.playClick();
                onRegionChange(e.target.value);
              }}
              className="bg-transparent text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="All" className="bg-slate-900">All Regions</option>
              <option value="Global" className="bg-slate-900">Global</option>
              <option value="APAC" className="bg-slate-900">APAC</option>
              <option value="North America" className="bg-slate-900">North America</option>
              <option value="EMEA" className="bg-slate-900">EMEA</option>
              <option value="LatAm" className="bg-slate-900">LatAm</option>
            </select>
          </div>

          {/* Min Impact Score Slider */}
          <div className="flex items-center gap-2 text-xs font-mono bg-slate-900 px-2.5 py-1 rounded-lg border border-slate-800">
            <span className="text-slate-500">MIN IMPACT:</span>
            <input
              type="range"
              min="70"
              max="95"
              step="1"
              value={minImpact}
              onChange={(e) => {
                onMinImpactChange(Number(e.target.value));
              }}
              className="w-14 accent-cyan-400 cursor-pointer"
            />
            <span className="text-cyan-400 font-bold w-5 text-right">{minImpact}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
