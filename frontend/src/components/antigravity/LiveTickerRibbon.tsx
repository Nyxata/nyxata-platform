"use client";

import React, { useEffect, useState } from "react";
import { financialAssets } from "@/data/intelligenceData";
import { TrendingUp, TrendingDown, Activity } from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface LiveTickerRibbonProps {
  onSelectAsset?: (symbol: string) => void;
}

export const LiveTickerRibbon: React.FC<LiveTickerRibbonProps> = ({ onSelectAsset }) => {
  const [assets, setAssets] = useState(financialAssets);
  const [highlightedSymbol, setHighlightedSymbol] = useState<string | null>(null);

  // Subtle real-time price fluctuation simulation every 4 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      setAssets((prev) => {
        const randomIndex = Math.floor(Math.random() * prev.length);
        const item = prev[randomIndex];
        // small realistic tick (-0.15% to +0.15%)
        const delta = (Math.random() * 0.003 - 0.0015) * item.price;
        const newPrice = Number((item.price + delta).toFixed(2));
        const newChangeVal = Number((item.changeValue + delta).toFixed(2));
        const newChangePct = Number(((newChangeVal / (item.price - newChangeVal)) * 100).toFixed(2));

        setHighlightedSymbol(item.symbol);
        setTimeout(() => setHighlightedSymbol(null), 1500);

        return prev.map((a, idx) =>
          idx === randomIndex
            ? { ...a, price: newPrice, changeValue: newChangeVal, changePercent: newChangePct }
            : a
        );
      });
    }, 4000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="w-full bg-[#070b14]/90 border-y border-cyan-500/15 py-1.5 px-3 overflow-hidden select-none flex items-center font-mono text-xs">
      <div className="flex items-center gap-1.5 pr-4 border-r border-slate-800 text-cyan-400 font-semibold tracking-wider uppercase shrink-0 text-[11px]">
        <Activity className="w-3.5 h-3.5 animate-pulse text-cyan-400" />
        <span>LIVE WIRES</span>
      </div>

      <div className="flex items-center gap-6 overflow-x-auto no-scrollbar scroll-smooth pl-4">
        {assets.map((asset) => {
          const isPositive = asset.changePercent >= 0;
          const isTicked = highlightedSymbol === asset.symbol;

          return (
            <button
              key={asset.symbol}
              onClick={() => {
                soundManager.playClick();
                onSelectAsset?.(asset.symbol);
              }}
              className={`flex items-center gap-2 px-2 py-0.5 rounded transition-all duration-300 hover:bg-slate-800/60 shrink-0 ${
                isTicked ? "bg-cyan-500/15 scale-105" : ""
              }`}
            >
              <span className="font-semibold text-slate-200">{asset.symbol}</span>
              <span className="text-slate-400">
                {asset.category === "crypto" || asset.category === "commodities"
                  ? `$${asset.price.toLocaleString("en-US", { minimumFractionDigits: 2 })}`
                  : asset.price.toLocaleString("en-US", { minimumFractionDigits: 2 })}
              </span>
              <span
                className={`flex items-center text-[10px] font-bold px-1 rounded ${
                  isPositive
                    ? "text-emerald-400 bg-emerald-500/10"
                    : "text-rose-400 bg-rose-500/10"
                }`}
              >
                {isPositive ? (
                  <TrendingUp className="w-2.5 h-2.5 mr-0.5" />
                ) : (
                  <TrendingDown className="w-2.5 h-2.5 mr-0.5" />
                )}
                {isPositive ? "+" : ""}
                {asset.changePercent.toFixed(2)}%
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
