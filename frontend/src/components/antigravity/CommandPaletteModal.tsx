"use client";

import React, { useState, useEffect } from "react";
import {
  worldIntelligenceItems,
  aiIntelligenceItems,
  financialAssets,
  investmentTheses,
  alertItems,
} from "@/data/intelligenceData";
import { IntelligenceItem } from "@/types/intelligence";
import { Search, X, Globe2, Cpu, TrendingUp, Briefcase, AlertOctagon, ArrowRight } from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface CommandPaletteModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectItem: (item: IntelligenceItem) => void;
  onSelectFinancialSymbol?: (symbol: string) => void;
}

export const CommandPaletteModal: React.FC<CommandPaletteModalProps> = ({
  isOpen,
  onClose,
  onSelectItem,
  onSelectFinancialSymbol,
}) => {
  const [query, setQuery] = useState("");

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    if (isOpen) {
      window.addEventListener("keydown", handleKeyDown);
    }
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const q = query.toLowerCase();

  const matchingWorld = worldIntelligenceItems.filter(
    (i) => i.title.toLowerCase().includes(q) || i.category.toLowerCase().includes(q) || i.summary.some(s => s.toLowerCase().includes(q))
  );

  const matchingAi = aiIntelligenceItems.filter(
    (i) => i.title.toLowerCase().includes(q) || i.category.toLowerCase().includes(q) || i.summary.some(s => s.toLowerCase().includes(q))
  );

  const matchingFinancial = financialAssets.filter(
    (a) => a.symbol.toLowerCase().includes(q) || a.name.toLowerCase().includes(q)
  );

  const matchingTheses = investmentTheses.filter(
    (t) => t.ticker.toLowerCase().includes(q) || t.companyName.toLowerCase().includes(q)
  );

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 p-4 bg-slate-950/80 backdrop-blur-md animate-fadeIn">
      <div className="bg-[#070b16] border border-cyan-500/40 rounded-2xl w-full max-w-2xl overflow-hidden shadow-2xl flex flex-col max-h-[75vh]">
        {/* Input Bar */}
        <div className="p-4 border-b border-slate-800 flex items-center gap-3 bg-[#0a0f22]">
          <Search className="w-5 h-5 text-cyan-400" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search global intelligence, AI research, market tickers, or risk alerts..."
            className="flex-1 bg-transparent text-white placeholder-slate-500 focus:outline-none text-sm font-sans"
          />
          {query && (
            <button onClick={() => setQuery("")} className="text-slate-400 hover:text-white">
              <X className="w-4 h-4" />
            </button>
          )}
          <kbd className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-slate-400 border border-slate-700">
            ESC
          </kbd>
        </div>

        {/* Results List */}
        <div className="p-4 overflow-y-auto space-y-4 font-mono text-xs">
          {/* Financial Assets */}
          {matchingFinancial.length > 0 && (
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-wider block mb-2 font-bold">
                Financial Tickers & Assets ({matchingFinancial.length})
              </span>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {matchingFinancial.slice(0, 6).map((asset) => (
                  <button
                    key={asset.symbol}
                    onClick={() => {
                      soundManager.playClick();
                      onSelectFinancialSymbol?.(asset.symbol);
                      onClose();
                    }}
                    className="p-2 rounded bg-slate-900 hover:bg-cyan-950/40 border border-slate-800 hover:border-cyan-500/40 text-left transition-colors flex items-center justify-between"
                  >
                    <div>
                      <div className="font-bold text-white">{asset.symbol}</div>
                      <div className="text-[10px] text-slate-400 truncate">{asset.name}</div>
                    </div>
                    <span
                      className={`text-[10px] font-bold ${
                        asset.changePercent >= 0 ? "text-emerald-400" : "text-rose-400"
                      }`}
                    >
                      {asset.changePercent >= 0 ? "+" : ""}
                      {asset.changePercent.toFixed(1)}%
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* World Intelligence */}
          {matchingWorld.length > 0 && (
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-wider block mb-2 font-bold">
                World Intelligence Events ({matchingWorld.length})
              </span>
              <div className="space-y-1.5">
                {matchingWorld.slice(0, 4).map((item) => (
                  <button
                    key={item.id}
                    onClick={() => {
                      soundManager.playClick();
                      onSelectItem(item);
                      onClose();
                    }}
                    className="w-full p-2.5 rounded bg-slate-900/80 hover:bg-cyan-950/30 border border-slate-800 hover:border-cyan-500/40 text-left transition-colors flex items-center justify-between group"
                  >
                    <div className="space-y-0.5 max-w-[85%]">
                      <div className="text-white font-bold truncate text-xs">{item.title}</div>
                      <div className="text-[10px] text-slate-400">{item.category} • Impact {item.impactScore}/100</div>
                    </div>
                    <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-cyan-400 transition-colors" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* AI Intelligence */}
          {matchingAi.length > 0 && (
            <div>
              <span className="text-[10px] text-slate-500 uppercase tracking-wider block mb-2 font-bold">
                AI Intelligence & Research ({matchingAi.length})
              </span>
              <div className="space-y-1.5">
                {matchingAi.slice(0, 4).map((item) => (
                  <button
                    key={item.id}
                    onClick={() => {
                      soundManager.playClick();
                      onSelectItem(item);
                      onClose();
                    }}
                    className="w-full p-2.5 rounded bg-slate-900/80 hover:bg-indigo-950/30 border border-slate-800 hover:border-indigo-500/40 text-left transition-colors flex items-center justify-between group"
                  >
                    <div className="space-y-0.5 max-w-[85%]">
                      <div className="text-white font-bold truncate text-xs">{item.title}</div>
                      <div className="text-[10px] text-slate-400">{item.category} • Impact {item.impactScore}/100</div>
                    </div>
                    <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 transition-colors" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* No results */}
          {matchingWorld.length === 0 && matchingAi.length === 0 && matchingFinancial.length === 0 && (
            <div className="py-8 text-center text-slate-500 text-xs">
              No matching intelligence reports found for &quot;{query}&quot;.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
