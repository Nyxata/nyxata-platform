"use client";

import React, { useState } from "react";
import { stockLeadersData, StockLeader } from "@/data/intelligenceData";
import {
  Briefcase,
  TrendingUp,
  Target,
  Sparkles,
  ShieldCheck,
  CheckCircle2,
  DollarSign,
  Award,
  Flame,
  ArrowUpRight,
  Layers,
  Zap,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

export const InvestmentIntelligenceSection: React.FC = () => {
  const [selectedStock, setSelectedStock] = useState<StockLeader>(stockLeadersData[0]);
  const [activeTab, setActiveTab] = useState<"best" | "high">("best");

  return (
    <div className="space-y-6 max-w-[1500px] mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400">
              <Briefcase className="w-5 h-5" />
            </span>
            <h2 className="text-xl font-bold tracking-tight text-white">
              Investment Intelligence: Whose Stocks Are High & Best Companies to Invest In
            </h2>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Institutional conviction stock ratings, upside price targets, and high-momentum leaders in AI, clean nuclear power, and semiconductor monopolies.
          </p>
        </div>

        {/* View Switcher Tabs */}
        <div className="flex items-center p-1 rounded-xl bg-slate-900 border border-slate-800">
          <button
            onClick={() => {
              soundManager.playClick();
              setActiveTab("best");
            }}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              activeTab === "best"
                ? "bg-amber-500/20 text-amber-300 border border-amber-500/40 shadow-sm"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Award className="w-3.5 h-3.5 text-amber-400" />
            <span>Which Company Is Best to Invest In</span>
          </button>

          <button
            onClick={() => {
              soundManager.playClick();
              setActiveTab("high");
            }}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
              activeTab === "high"
                ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 shadow-sm"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
            <span>Whose Stocks Are High (Momentum)</span>
          </button>
        </div>
      </div>

      {/* VIEW 1: WHICH COMPANY IS BEST TO INVEST IN */}
      {activeTab === "best" && (
        <div className="space-y-5">
          {/* Quick Comparison Summary Table / Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {stockLeadersData.map((stock, idx) => {
              const isSelected = selectedStock.ticker === stock.ticker;

              return (
                <div
                  key={stock.ticker}
                  onClick={() => {
                    soundManager.playClick();
                    setSelectedStock(stock);
                  }}
                  className={`p-5 rounded-xl border cursor-pointer transition-all duration-200 backdrop-blur-xl flex flex-col justify-between ${
                    isSelected
                      ? "bg-[#141208] border-amber-500/60 shadow-xl shadow-amber-950/30 scale-[1.02]"
                      : "bg-[#090d1a]/85 hover:bg-[#0d1326] border-slate-800 hover:border-slate-700"
                  }`}
                >
                  <div>
                    {/* Top Row: Rank & Rating */}
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-bold font-mono px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        {stock.bestToInvestRating}
                      </span>
                      <span className="text-xs font-bold font-mono text-emerald-400 px-2 py-0.5 rounded bg-emerald-950/40 border border-emerald-800/40">
                        {stock.convictionVerdict}
                      </span>
                    </div>

                    {/* Ticker & Name */}
                    <div className="flex items-baseline justify-between mb-1">
                      <h3 className="text-xl font-black text-white font-mono">{stock.ticker}</h3>
                      <span className="text-lg font-bold text-white font-mono">{stock.currentPrice}</span>
                    </div>
                    <div className="text-xs text-slate-400 mb-3">{stock.name}</div>

                    {/* Target Price & Upside */}
                    <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800/80 mb-3 text-xs font-mono">
                      <div className="flex items-center justify-between text-slate-400 mb-1">
                        <span>Target Price:</span>
                        <span className="text-emerald-400 font-bold text-sm">{stock.targetPrice}</span>
                      </div>
                      <div className="flex items-center justify-between text-slate-400">
                        <span>Projected Upside:</span>
                        <span className="text-emerald-300 font-bold text-sm">{stock.upside}</span>
                      </div>
                    </div>

                    {/* Key Investment Thesis */}
                    <p className="text-xs text-slate-300 leading-relaxed font-sans line-clamp-3">
                      {stock.keyThesis}
                    </p>
                  </div>

                  {/* Card Bottom Meta */}
                  <div className="pt-3 border-t border-slate-800/60 mt-3 flex items-center justify-between text-[11px] font-mono text-slate-400">
                    <span>Risk: <strong className="text-slate-300">{stock.riskRating}</strong></span>
                    <span className="text-amber-400 font-semibold flex items-center gap-0.5">
                      <span>Full Thesis</span>
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Deep Dive Box for Active Selected Best Investment */}
          <div className="bg-[#090d1c]/90 border border-amber-500/40 rounded-xl p-5 sm:p-6 backdrop-blur-xl shadow-2xl">
            <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800">
              <div>
                <div className="flex items-center gap-3">
                  <span className="text-2xl font-black text-white font-mono">{selectedStock.ticker}</span>
                  <span className="text-base font-semibold text-slate-200">{selectedStock.name}</span>
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40 font-bold">
                    {selectedStock.bestToInvestRating}
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Current: <strong className="text-white font-mono">{selectedStock.currentPrice}</strong> | Target:{" "}
                  <strong className="text-emerald-400 font-mono">{selectedStock.targetPrice}</strong> ({selectedStock.upside} expected upside)
                </p>
              </div>

              <div className="flex items-center gap-3 font-mono text-xs">
                <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">VERDICT</span>
                  <span className="text-emerald-400 font-bold text-sm">{selectedStock.convictionVerdict}</span>
                </div>
                <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">1-YEAR GAIN</span>
                  <span className="text-emerald-400 font-bold text-sm">{selectedStock.gain1Y}</span>
                </div>
                <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">MARKET CAP</span>
                  <span className="text-slate-200 font-semibold">{selectedStock.marketCap}</span>
                </div>
              </div>
            </div>

            {/* Why Invest Now Detailed Breakdown */}
            <div className="mt-4 space-y-3">
              <h4 className="text-xs font-mono font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-amber-400" />
                <span>Why This Company Is Best to Invest In Now:</span>
              </h4>
              <p className="text-sm text-slate-200 leading-relaxed font-sans">
                {selectedStock.keyThesis}
              </p>

              <div className="p-3.5 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono space-y-1.5">
                <div className="text-slate-400">
                  <strong>Why The Stock Is Surging:</strong> {selectedStock.whySoaring}
                </div>
                <div className="text-slate-400">
                  <strong>Risk Assessment:</strong> Rated {selectedStock.riskRating} risk profile due to secular multi-year customer lock-in and high barriers to entry.
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* VIEW 2: WHOSE STOCKS ARE HIGH (MOMENTUM LEADERS) */}
      {activeTab === "high" && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 text-xs font-mono text-slate-300">
            <span className="text-emerald-400 font-bold">ALL-TIME HIGH & MOMENTUM SCREENER:</span> Highlighting companies whose stocks have surged +50% to +240% over the last 12 months with persistent institutional accumulation.
          </div>

          <div className="space-y-3">
            {stockLeadersData.map((stock) => (
              <div
                key={stock.ticker}
                className="p-4 rounded-xl bg-[#090d1a]/85 border border-slate-800 hover:border-emerald-500/40 transition-colors flex flex-col md:flex-row md:items-center justify-between gap-4"
              >
                <div className="flex items-start sm:items-center gap-3">
                  <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 shrink-0 font-mono font-bold text-sm">
                    {stock.ticker}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h4 className="font-bold text-white text-base">{stock.name}</h4>
                      <span className="text-xs font-mono font-bold px-2 py-0.2 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                        {stock.gain1Y} (1Y)
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {stock.whySoaring}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-4 shrink-0 font-mono text-xs">
                  <div className="text-right">
                    <div className="text-base font-bold text-white">{stock.currentPrice}</div>
                    <div className="text-[11px] text-emerald-400 font-semibold">{stock.gain1M} in past month</div>
                  </div>

                  <div className="p-2 rounded-lg bg-slate-900 border border-slate-800 text-center">
                    <span className="text-[10px] text-slate-500 block">TARGET</span>
                    <span className="text-cyan-400 font-bold text-xs">{stock.targetPrice}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
