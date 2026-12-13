"use client";

import React, { useState } from "react";
import { GlobalHotspot } from "@/types/intelligence";
import { globalHotspots } from "@/data/intelligenceData";
import { X, MapPin, Radio, AlertOctagon, Flame, ArrowUpRight, Globe2, Compass } from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface GlobalHeatmapModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectHotspotItem?: (intelligenceId: string) => void;
  targetCoords?: { x: number; y: number; locationName: string } | null;
}

export const GlobalHeatmapModal: React.FC<GlobalHeatmapModalProps> = ({
  isOpen,
  onClose,
  onSelectHotspotItem,
  targetCoords,
}) => {
  const [selectedHotspot, setSelectedHotspot] = useState<GlobalHotspot | null>(
    globalHotspots[0]
  );

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-xl animate-fadeIn">
      <div className="bg-[#060a16] border border-cyan-500/30 rounded-2xl w-full max-w-6xl overflow-hidden shadow-2xl flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-[#080d1e]/80">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
              <Globe2 className="w-5 h-5 animate-spin-slow" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2 font-mono">
                ANTIGRAVITY GLOBAL GEOPOLITICAL HEATMAP
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                  LIVE SATELLITE OVERLAY
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                Spatial tracking of critical maritime chokepoints, semiconductor fab corridors, and sovereign energy axes.
              </p>
            </div>
          </div>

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

        {/* World Map Container & Interactive Canvas */}
        <div className="relative flex-1 min-h-[420px] bg-[#030611] p-6 flex items-center justify-center overflow-hidden">
          {/* Subtle Latitude / Longitude Grid */}
          <div className="absolute inset-0 bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:24px_24px] opacity-40 pointer-events-none" />

          {/* SVG Stylized World Map Silhouette */}
          <div className="relative w-full max-w-4xl aspect-[2/1] select-none">
            <svg
              viewBox="0 0 1000 500"
              className="w-full h-full text-slate-800/40"
              fill="currentColor"
            >
              {/* Simplified world continent path silhouettes for high-speed crisp rendering */}
              <g fill="#0e172a" stroke="#1e293b" strokeWidth="1.5">
                {/* North America */}
                <path d="M 120 70 Q 180 50 250 80 Q 280 120 270 170 Q 220 220 200 280 Q 150 260 120 200 Q 100 130 120 70 Z" />
                {/* Central America & Caribbean */}
                <path d="M 200 280 Q 230 310 260 340 Q 250 350 230 330 Z" />
                {/* South America */}
                <path d="M 260 330 Q 320 340 350 400 Q 330 480 280 470 Q 250 420 260 330 Z" />
                {/* Europe */}
                <path d="M 450 80 Q 530 60 550 120 Q 510 160 480 170 Q 440 140 450 80 Z" />
                {/* Africa */}
                <path d="M 460 180 Q 560 180 580 260 Q 550 380 500 400 Q 440 320 460 180 Z" />
                {/* Asia */}
                <path d="M 550 70 Q 750 40 850 110 Q 880 220 780 260 Q 680 220 580 160 Z" />
                {/* Australia */}
                <path d="M 760 330 Q 850 320 860 390 Q 800 430 760 390 Z" />
              </g>

              {/* Equator & Prime Meridian subtle guide dashes */}
              <line x1="0" y1="250" x2="1000" y2="250" stroke="#334155" strokeDasharray="3 6" strokeWidth="0.8" opacity="0.4" />
              <line x1="500" y1="0" x2="500" y2="500" stroke="#334155" strokeDasharray="3 6" strokeWidth="0.8" opacity="0.4" />
            </svg>

            {/* Interactive Hotspot Beacon Markers */}
            {globalHotspots.map((hotspot) => {
              const isSelected = selectedHotspot?.id === hotspot.id;
              const isCrit = hotspot.threatLevel === "CRITICAL";

              return (
                <div
                  key={hotspot.id}
                  style={{ left: `${hotspot.x}%`, top: `${hotspot.y}%` }}
                  className="absolute -translate-x-1/2 -translate-y-1/2 cursor-pointer group z-20"
                  onClick={() => {
                    soundManager.playAlert();
                    setSelectedHotspot(hotspot);
                  }}
                >
                  {/* Outer Pulsing Wave */}
                  <div
                    className={`absolute inset-0 rounded-full animate-ping opacity-75 ${
                      isCrit ? "bg-rose-500" : "bg-cyan-400"
                    }`}
                    style={{ width: "24px", height: "24px", left: "-6px", top: "-6px" }}
                  />

                  {/* Core Radar Dot */}
                  <div
                    className={`relative w-3.5 h-3.5 rounded-full border-2 transition-transform duration-200 group-hover:scale-150 ${
                      isCrit
                        ? "bg-rose-600 border-white shadow-lg shadow-rose-500/80"
                        : "bg-cyan-500 border-white shadow-lg shadow-cyan-500/80"
                    } ${isSelected ? "scale-150 ring-4 ring-cyan-400/40" : ""}`}
                  />

                  {/* Small Label Pill */}
                  <div className="hidden sm:block absolute top-5 left-1/2 -translate-x-1/2 whitespace-nowrap bg-slate-950/90 border border-slate-700/80 text-[10px] font-mono px-1.5 py-0.5 rounded text-slate-300 pointer-events-none group-hover:text-white group-hover:border-cyan-400 transition-colors">
                    {hotspot.name.split("/")[0]}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Selected Hotspot Intelligence Drawer / Bar */}
        {selectedHotspot && (
          <div className="p-5 border-t border-slate-800 bg-[#070c1a] flex flex-col sm:flex-row sm:items-center justify-between gap-4 font-mono text-xs">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    selectedHotspot.threatLevel === "CRITICAL"
                      ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                      : "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                  }`}
                >
                  THREAT: {selectedHotspot.threatLevel}
                </span>
                <span className="text-white font-bold text-sm">{selectedHotspot.name}</span>
              </div>
              <p className="text-slate-300 text-xs font-sans">
                {selectedHotspot.summary}
              </p>
            </div>

            <button
              onClick={() => {
                soundManager.playClick();
                onSelectHotspotItem?.(selectedHotspot.relatedIntelligenceId);
                onClose();
              }}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold hover:from-cyan-400 hover:to-blue-500 transition-all text-xs shrink-0 shadow-md shadow-cyan-500/20"
            >
              <span>Examine Intelligence Brief</span>
              <ArrowUpRight className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
