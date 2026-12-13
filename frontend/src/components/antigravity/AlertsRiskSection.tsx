"use client";

import React, { useState } from "react";
import { AlertItem } from "@/types/intelligence";
import {
  AlertOctagon,
  ShieldAlert,
  Flame,
  Activity,
  Radio,
  MapPin,
  Clock,
  ArrowRight,
  ShieldCheck,
  AlertTriangle,
  Volume2,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface AlertsRiskSectionProps {
  alerts: AlertItem[];
  onSelectCoordinates?: (coords: { x: number; y: number; locationName: string }) => void;
}

export const AlertsRiskSection: React.FC<AlertsRiskSectionProps> = ({
  alerts,
  onSelectCoordinates,
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string>("All");

  const categories = ["All", "Geopolitical", "Cyber Warfare", "Market Volatility", "Infrastructure", "Climate / Supply"];

  const filteredAlerts = alerts.filter((a) => {
    if (selectedCategory === "All") return true;
    return a.category.toLowerCase().includes(selectedCategory.toLowerCase());
  });

  const triggerTestAlert = () => {
    soundManager.playAlert();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-800/80 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400">
              <AlertOctagon className="w-4 h-4 animate-pulse" />
            </span>
            <h2 className="text-xl font-bold tracking-tight text-white">
              Alerts & Critical Risks
            </h2>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30 font-bold">
              SYSTEMIC THREAT MATRIX
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time geopolitical flashpoints, cyber warfare vectors, market volatility spikes, and early-warning tripwires.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={triggerTestAlert}
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-mono rounded bg-slate-900 border border-slate-800 text-slate-300 hover:text-cyan-300 hover:border-cyan-500/40 transition-colors"
          >
            <Volume2 className="w-3.5 h-3.5 text-cyan-400" />
            <span>Test Audio Alert</span>
          </button>
        </div>
      </div>

      {/* Volatility & Systemic Stress Gauge Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {/* VIX Stress Meter */}
        <div className="p-4 rounded-xl bg-[#0d0d1c]/80 border border-slate-800 backdrop-blur-xl">
          <div className="flex items-center justify-between mb-1 text-xs font-mono">
            <span className="text-slate-400">CBOE VIX VOLATILITY</span>
            <span className="text-rose-400 font-bold">18.42 (+14.2%)</span>
          </div>
          <div className="text-xl font-black text-white font-mono mb-2">ELEVATED SPREAD</div>
          <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
            <div className="bg-gradient-to-r from-emerald-500 via-amber-500 to-rose-500 h-full w-[65%]" />
          </div>
          <span className="text-[10px] text-slate-500 font-mono mt-1 block">Institutional put-spread volume elevated</span>
        </div>

        {/* MOVE Treasury Volatility */}
        <div className="p-4 rounded-xl bg-[#0d0d1c]/80 border border-slate-800 backdrop-blur-xl">
          <div className="flex items-center justify-between mb-1 text-xs font-mono">
            <span className="text-slate-400">MOVE INDEX (TREASURY VOL)</span>
            <span className="text-amber-400 font-bold">112.50 (+6.8%)</span>
          </div>
          <div className="text-xl font-black text-white font-mono mb-2">AUCTION TAIL SENSITIVE</div>
          <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
            <div className="bg-gradient-to-r from-emerald-500 via-amber-500 to-rose-500 h-full w-[58%]" />
          </div>
          <span className="text-[10px] text-slate-500 font-mono mt-1 block">Refinancing supply absorption watch</span>
        </div>

        {/* Geopolitical Flashpoint Index */}
        <div className="p-4 rounded-xl bg-[#0d0d1c]/80 border border-slate-800 backdrop-blur-xl">
          <div className="flex items-center justify-between mb-1 text-xs font-mono">
            <span className="text-slate-400">GEOPOLITICAL FLASHPOINT INDEX</span>
            <span className="text-rose-400 font-bold">84 / 100</span>
          </div>
          <div className="text-xl font-black text-white font-mono mb-2">CRITICAL SURVEILLANCE</div>
          <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
            <div className="bg-gradient-to-r from-emerald-500 via-amber-500 to-rose-500 h-full w-[84%]" />
          </div>
          <span className="text-[10px] text-slate-500 font-mono mt-1 block">Hormuz & Bab-el-Mandeb chokepoint alert</span>
        </div>
      </div>

      {/* Category Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => {
              soundManager.playClick();
              setSelectedCategory(cat);
            }}
            className={`px-3 py-1 rounded-lg text-xs font-mono transition-colors ${
              selectedCategory === cat
                ? "bg-rose-500/20 text-rose-300 border border-rose-500/40 font-bold"
                : "bg-slate-900/60 text-slate-400 hover:text-slate-200 border border-slate-800"
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Alerts Stream List */}
      <div className="space-y-4">
        {filteredAlerts.map((alert) => {
          const isCritical = alert.severity === "CRITICAL";
          const isElevated = alert.severity === "ELEVATED";

          return (
            <div
              key={alert.id}
              className={`p-5 rounded-xl border transition-all duration-200 backdrop-blur-xl ${
                isCritical
                  ? "bg-[#18090b]/80 border-rose-500/50 shadow-lg shadow-rose-950/40"
                  : isElevated
                  ? "bg-[#140f09]/80 border-amber-500/40 shadow-lg shadow-amber-950/20"
                  : "bg-[#090d1c]/80 border-slate-800"
              }`}
            >
              {/* Header Badges */}
              <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <span
                    className={`text-xs font-mono px-2 py-0.5 rounded font-black tracking-wider flex items-center gap-1.5 ${
                      isCritical
                        ? "bg-rose-500 text-white animate-pulse"
                        : isElevated
                        ? "bg-amber-500 text-slate-950"
                        : "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                    }`}
                  >
                    <Radio className="w-3 h-3" />
                    <span>{alert.severity}</span>
                  </span>

                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800">
                    {alert.category}
                  </span>

                  <span className="text-[11px] font-mono text-slate-400 flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {alert.timestamp}
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  <div className="flex items-center gap-1 text-xs font-mono font-bold text-rose-300 px-2 py-0.5 rounded bg-rose-950/40 border border-rose-800/40">
                    <Flame className="w-3.5 h-3.5 text-rose-400" />
                    <span>Impact: {alert.impactScore}/100</span>
                  </div>

                  <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-900 text-slate-400 border border-slate-800">
                    STATUS: {alert.status.toUpperCase()}
                  </span>
                </div>
              </div>

              {/* Headline & Detail */}
              <h3 className="text-base font-bold text-white mb-1.5 leading-snug">
                {alert.headline}
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed mb-3">
                {alert.detail}
              </p>

              {/* Recommended Mitigation Protocol Box */}
              <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800/80 mb-3 text-xs font-mono">
                <div className="text-cyan-400 font-bold mb-1 flex items-center gap-1.5 text-[11px]">
                  <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
                  <span>MANDATED CONTINGENCY PROTOCOL:</span>
                </div>
                <p className="text-slate-300 font-sans text-xs leading-relaxed">
                  {alert.recommendedProtocol}
                </p>
              </div>

              {/* Location & Map Link */}
              <div className="flex items-center justify-between text-xs font-mono text-slate-400 pt-2 border-t border-slate-800/60">
                <div className="flex items-center gap-1.5 text-slate-300">
                  <MapPin className="w-3.5 h-3.5 text-rose-400" />
                  <span>{alert.coordinates.locationName}</span>
                </div>

                <button
                  onClick={() => {
                    soundManager.playClick();
                    onSelectCoordinates?.(alert.coordinates);
                  }}
                  className="text-cyan-400 hover:text-cyan-300 font-semibold flex items-center gap-1 transition-colors"
                >
                  <span>Pinpoint on Heatmap</span>
                  <ArrowRight className="w-3 h-3" />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
