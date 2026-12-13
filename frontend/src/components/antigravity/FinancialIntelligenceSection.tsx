"use client";

import React, { useState } from "react";
import { FinancialAsset } from "@/types/intelligence";
import {
  TrendingUp,
  TrendingDown,
  Activity,
  BarChart3,
  DollarSign,
  Layers,
  ArrowUpRight,
  ShieldAlert,
  Flame,
  Clock,
  Compass,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface FinancialIntelligenceSectionProps {
  assets: FinancialAsset[];
  initialSymbol?: string;
}

export const FinancialIntelligenceSection: React.FC<FinancialIntelligenceSectionProps> = ({
  assets,
  initialSymbol = "SPX",
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [selectedSymbol, setSelectedSymbol] = useState<string>(initialSymbol);
  const [timeframe, setTimeframe] = useState<"1D" | "1W" | "1M" | "1Y">("1D");
  const [hoveredPointIndex, setHoveredPointIndex] = useState<number | null>(null);

  const activeAsset = assets.find((a) => a.symbol === selectedSymbol) || assets[0];

  const filteredAssets = assets.filter((asset) => {
    if (selectedCategory === "all") return true;
    return asset.category === selectedCategory;
  });

  // Calculate SVG Chart path points for active asset
  const chartData = activeAsset.historicalData[timeframe] || activeAsset.sparkline;
  const minVal = Math.min(...chartData);
  const maxVal = Math.max(...chartData);
  const range = maxVal - minVal || 1;

  const svgWidth = 800;
  const svgHeight = 260;
  const paddingX = 40;
  const paddingY = 30;

  const points = chartData.map((val, idx) => {
    const x = paddingX + (idx / (chartData.length - 1)) * (svgWidth - 2 * paddingX);
    const y = svgHeight - paddingY - ((val - minVal) / range) * (svgHeight - 2 * paddingY);
    return { x, y, val };
  });

  const pathD = points.reduce((acc, curr, idx) => {
    return idx === 0 ? `M ${curr.x} ${curr.y}` : `${acc} L ${curr.x} ${curr.y}`;
  }, "");

  const areaD = `${pathD} L ${points[points.length - 1].x} ${svgHeight - paddingY} L ${points[0].x} ${svgHeight - paddingY} Z`;

  const isAssetUp = activeAsset.changePercent >= 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-800/80 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              <TrendingUp className="w-4 h-4" />
            </span>
            <h2 className="text-xl font-bold tracking-tight text-white">
              Financial Intelligence
            </h2>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-bold">
              CROSS-ASSET TELEMETRY
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Global indices, commodities, currencies, and digital assets tracked with institutional risk overlays.
          </p>
        </div>

        {/* Category Filters */}
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          {["all", "indices", "commodities", "forex", "crypto"].map((cat) => (
            <button
              key={cat}
              onClick={() => {
                soundManager.playClick();
                setSelectedCategory(cat);
              }}
              className={`px-3 py-1 rounded-lg text-xs font-mono uppercase tracking-wider transition-colors ${
                selectedCategory === cat
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "bg-slate-900/60 text-slate-400 hover:text-slate-200 border border-slate-800"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Main Interactive Chart & Telemetry Box */}
      <div className="bg-[#080d1c]/90 border border-slate-800 rounded-xl p-5 backdrop-blur-xl shadow-xl">
        {/* Top Asset Summary Row */}
        <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
          <div>
            <div className="flex items-center gap-2.5">
              <span className="text-2xl font-black text-white font-mono">{activeAsset.symbol}</span>
              <span className="text-sm font-semibold text-slate-300">{activeAsset.name}</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 uppercase">
                {activeAsset.category}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-cyan-400" />
              <span>{activeAsset.keyDriver}</span>
            </p>
          </div>

          {/* Price, Change, and Timeframe Selectors */}
          <div className="flex items-center gap-4 flex-wrap">
            <div className="text-right font-mono">
              <div className="text-2xl font-bold text-white">
                {activeAsset.category === "crypto" || activeAsset.category === "commodities" ? "$" : ""}
                {activeAsset.price.toLocaleString("en-US", { minimumFractionDigits: 2 })}
              </div>
              <div
                className={`flex items-center justify-end text-xs font-bold gap-1 ${
                  isAssetUp ? "text-emerald-400" : "text-rose-400"
                }`}
              >
                {isAssetUp ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                <span>
                  {isAssetUp ? "+" : ""}
                  {activeAsset.changeValue.toFixed(2)} ({isAssetUp ? "+" : ""}
                  {activeAsset.changePercent.toFixed(2)}%)
                </span>
              </div>
            </div>

            {/* Timeframe Buttons */}
            <div className="flex items-center p-1 rounded-lg bg-slate-900 border border-slate-800">
              {(["1D", "1W", "1M", "1Y"] as const).map((tf) => (
                <button
                  key={tf}
                  onClick={() => {
                    soundManager.playClick();
                    setTimeframe(tf);
                  }}
                  className={`px-2.5 py-1 text-xs font-mono rounded transition-colors ${
                    timeframe === tf
                      ? "bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/40"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  {tf}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* SVG Interactive Chart Canvas */}
        <div className="relative w-full h-[280px] my-3">
          <svg
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            className="w-full h-full overflow-visible select-none"
            preserveAspectRatio="none"
          >
            <defs>
              <linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1">
                <stop
                  offset="0%"
                  stopColor={isAssetUp ? "#10b981" : "#f43f5e"}
                  stopOpacity="0.35"
                />
                <stop
                  offset="100%"
                  stopColor={isAssetUp ? "#10b981" : "#f43f5e"}
                  stopOpacity="0.0"
                />
              </linearGradient>
            </defs>

            {/* Gridlines */}
            {[0.25, 0.5, 0.75].map((pct, idx) => {
              const y = paddingY + pct * (svgHeight - 2 * paddingY);
              return (
                <line
                  key={idx}
                  x1={paddingX}
                  y1={y}
                  x2={svgWidth - paddingX}
                  y2={y}
                  stroke="#1e293b"
                  strokeDasharray="4 4"
                  strokeWidth="1"
                />
              );
            })}

            {/* Filled Area */}
            <path d={areaD} fill="url(#areaGradient)" />

            {/* Main Price Line */}
            <path
              d={pathD}
              fill="none"
              stroke={isAssetUp ? "#10b981" : "#f43f5e"}
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />

            {/* Interactive Data Points */}
            {points.map((pt, idx) => (
              <circle
                key={idx}
                cx={pt.x}
                cy={pt.y}
                r={hoveredPointIndex === idx ? "5" : "3"}
                fill={hoveredPointIndex === idx ? "#ffffff" : isAssetUp ? "#10b981" : "#f43f5e"}
                stroke="#080d1c"
                strokeWidth="1.5"
                className="cursor-pointer transition-all duration-150"
                onMouseEnter={() => {
                  soundManager.playClick();
                  setHoveredPointIndex(idx);
                }}
                onMouseLeave={() => setHoveredPointIndex(null)}
              />
            ))}
          </svg>

          {/* Hover Tooltip Overlay */}
          {hoveredPointIndex !== null && points[hoveredPointIndex] && (
            <div
              className="absolute pointer-events-none bg-slate-900/95 border border-slate-700 px-2.5 py-1 rounded shadow-xl text-xs font-mono text-white -translate-x-1/2 -translate-y-12"
              style={{
                left: `${(points[hoveredPointIndex].x / svgWidth) * 100}%`,
                top: `${(points[hoveredPointIndex].y / svgHeight) * 100}%`,
              }}
            >
              <div className="font-bold">
                {activeAsset.category === "crypto" || activeAsset.category === "commodities" ? "$" : ""}
                {points[hoveredPointIndex].val.toLocaleString("en-US", { minimumFractionDigits: 2 })}
              </div>
              <div className="text-[10px] text-slate-400">Step {hoveredPointIndex + 1} of {points.length}</div>
            </div>
          )}
        </div>

        {/* Bottom Metrics Bar */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-slate-800/80 font-mono text-xs">
          <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/60">
            <span className="text-slate-500 block text-[10px]">24H HIGH / LOW</span>
            <span className="text-slate-200 font-semibold">
              ${activeAsset.high24h.toLocaleString()} / ${activeAsset.low24h.toLocaleString()}
            </span>
          </div>

          <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/60">
            <span className="text-slate-500 block text-[10px]">VOLUME (24H)</span>
            <span className="text-slate-200 font-semibold">{activeAsset.volume}</span>
          </div>

          <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/60">
            <span className="text-slate-500 block text-[10px]">SENTIMENT REGIME</span>
            <span
              className={`font-semibold ${
                activeAsset.sentiment === "Bullish"
                  ? "text-emerald-400"
                  : activeAsset.sentiment === "Bearish"
                  ? "text-rose-400"
                  : "text-slate-300"
              }`}
            >
              {activeAsset.sentiment} ({activeAsset.sentimentScore}%)
            </span>
          </div>

          <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/60">
            <span className="text-slate-500 block text-[10px]">CORRELATION STATUS</span>
            <span className="text-cyan-400 font-semibold">Risk-On Macro Spread</span>
          </div>
        </div>
      </div>

      {/* Grid of All Asset Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {filteredAssets.map((asset) => {
          const isUp = asset.changePercent >= 0;
          const isSelected = asset.symbol === selectedSymbol;

          return (
            <div
              key={asset.symbol}
              onClick={() => {
                soundManager.playClick();
                setSelectedSymbol(asset.symbol);
              }}
              className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 backdrop-blur-xl ${
                isSelected
                  ? "bg-[#0d162d] border-emerald-500/60 shadow-lg shadow-emerald-950/30 scale-[1.02]"
                  : "bg-[#080d1a]/80 hover:bg-[#0b1224] border-slate-800 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="font-bold text-sm text-white font-mono">{asset.symbol}</span>
                <span
                  className={`text-xs font-mono font-bold px-1.5 py-0.5 rounded flex items-center gap-0.5 ${
                    isUp ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"
                  }`}
                >
                  {isUp ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                  {isUp ? "+" : ""}
                  {asset.changePercent.toFixed(2)}%
                </span>
              </div>

              <div className="text-lg font-bold text-slate-100 font-mono mb-1">
                {asset.category === "crypto" || asset.category === "commodities" ? "$" : ""}
                {asset.price.toLocaleString("en-US", { minimumFractionDigits: 2 })}
              </div>

              <div className="text-xs text-slate-400 truncate mb-3">{asset.name}</div>

              {/* Mini Sparkline Bar */}
              <div className="h-6 flex items-end gap-1">
                {asset.sparkline.map((val, idx) => {
                  const min = Math.min(...asset.sparkline);
                  const max = Math.max(...asset.sparkline);
                  const h = Math.max(15, Math.round(((val - min) / (max - min || 1)) * 100));
                  return (
                    <div
                      key={idx}
                      className={`flex-1 rounded-sm transition-all duration-300 ${
                        isUp ? "bg-emerald-500/40 hover:bg-emerald-400" : "bg-rose-500/40 hover:bg-rose-400"
                      }`}
                      style={{ height: `${h}%` }}
                    />
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Cross-Asset Correlation Radar & Matrix */}
      <div className="bg-[#080d1c]/80 border border-slate-800/80 rounded-xl p-5 text-xs font-mono backdrop-blur-xl">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-cyan-400" />
            <h3 className="font-bold text-white text-sm">Cross-Asset 30-Day Correlation Matrix</h3>
          </div>
          <span className="text-slate-500 text-[11px]">Normalized Pearson Coeff (-1.0 to +1.0)</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 px-3">Asset</th>
                <th className="py-2 px-3">S&P 500 (SPX)</th>
                <th className="py-2 px-3">Gold (XAU)</th>
                <th className="py-2 px-3">Brent Crude</th>
                <th className="py-2 px-3">US Dollar (DXY)</th>
                <th className="py-2 px-3">Bitcoin (BTC)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              <tr>
                <td className="py-2 px-3 font-bold text-white">S&P 500</td>
                <td className="py-2 px-3 text-cyan-400 font-bold">1.00</td>
                <td className="py-2 px-3 text-emerald-400">+0.32</td>
                <td className="py-2 px-3 text-slate-400">+0.14</td>
                <td className="py-2 px-3 text-rose-400">-0.48</td>
                <td className="py-2 px-3 text-emerald-400">+0.68</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-bold text-white">Gold</td>
                <td className="py-2 px-3 text-emerald-400">+0.32</td>
                <td className="py-2 px-3 text-cyan-400 font-bold">1.00</td>
                <td className="py-2 px-3 text-emerald-400">+0.26</td>
                <td className="py-2 px-3 text-rose-400">-0.64</td>
                <td className="py-2 px-3 text-emerald-400">+0.42</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-bold text-white">Brent Crude</td>
                <td className="py-2 px-3 text-slate-400">+0.14</td>
                <td className="py-2 px-3 text-emerald-400">+0.26</td>
                <td className="py-2 px-3 text-cyan-400 font-bold">1.00</td>
                <td className="py-2 px-3 text-rose-400">-0.18</td>
                <td className="py-2 px-3 text-slate-400">+0.09</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-bold text-white">US Dollar (DXY)</td>
                <td className="py-2 px-3 text-rose-400">-0.48</td>
                <td className="py-2 px-3 text-rose-400">-0.64</td>
                <td className="py-2 px-3 text-rose-400">-0.18</td>
                <td className="py-2 px-3 text-cyan-400 font-bold">1.00</td>
                <td className="py-2 px-3 text-rose-400">-0.52</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-bold text-white">Bitcoin (BTC)</td>
                <td className="py-2 px-3 text-emerald-400">+0.68</td>
                <td className="py-2 px-3 text-emerald-400">+0.42</td>
                <td className="py-2 px-3 text-slate-400">+0.09</td>
                <td className="py-2 px-3 text-rose-400">-0.52</td>
                <td className="py-2 px-3 text-cyan-400 font-bold">1.00</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
