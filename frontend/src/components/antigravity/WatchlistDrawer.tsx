"use client";

import React from "react";
import { IntelligenceItem } from "@/types/intelligence";
import { Bookmark, X, Trash2, ArrowUpRight, Flame, Layers } from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface WatchlistDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  watchlistItems: IntelligenceItem[];
  onRemoveItem: (id: string) => void;
  onSelectItem: (item: IntelligenceItem) => void;
}

export const WatchlistDrawer: React.FC<WatchlistDrawerProps> = ({
  isOpen,
  onClose,
  watchlistItems,
  onRemoveItem,
  onSelectItem,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-end bg-slate-950/80 backdrop-blur-md animate-fadeIn">
      <div className="absolute inset-0" onClick={onClose} />

      <div className="relative w-full max-w-md h-full bg-[#070b16] border-l border-amber-500/30 shadow-2xl flex flex-col z-10 overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-[#0e101b]/90">
          <div className="flex items-center gap-2">
            <Bookmark className="w-5 h-5 text-amber-400 fill-amber-400/20" />
            <h3 className="font-bold text-white font-mono text-sm">
              EXECUTIVE WATCHLIST ({watchlistItems.length})
            </h3>
          </div>

          <button
            onClick={() => {
              soundManager.playClick();
              onClose();
            }}
            className="p-1.5 rounded-lg border border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3 font-mono text-xs">
          {watchlistItems.length === 0 ? (
            <div className="py-16 text-center text-slate-500 space-y-2">
              <Bookmark className="w-8 h-8 text-slate-700 mx-auto" />
              <p>Your executive watchlist is currently empty.</p>
              <p className="text-[11px] text-slate-600">
                Click the bookmark icon on any World or AI intelligence report to pin it here.
              </p>
            </div>
          ) : (
            watchlistItems.map((item) => (
              <div
                key={item.id}
                className="p-3 rounded-xl bg-slate-950 border border-slate-800 hover:border-amber-500/40 transition-colors flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-[10px] px-1.5 py-0.2 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      {item.category}
                    </span>
                    <div className="flex items-center gap-1 text-[11px] font-bold text-cyan-400">
                      <Flame className="w-3 h-3 text-cyan-400" />
                      <span>{item.impactScore}/100</span>
                    </div>
                  </div>

                  <h4
                    onClick={() => {
                      soundManager.playClick();
                      onSelectItem(item);
                      onClose();
                    }}
                    className="text-xs font-bold text-white hover:text-amber-300 cursor-pointer transition-colors leading-snug line-clamp-2"
                  >
                    {item.title}
                  </h4>
                </div>

                <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-900 text-[10px] text-slate-500">
                  <span>{item.region} • {item.timestamp}</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        soundManager.playClick();
                        onRemoveItem(item.id);
                      }}
                      className="text-slate-500 hover:text-rose-400 p-1"
                      title="Remove from watchlist"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => {
                        soundManager.playClick();
                        onSelectItem(item);
                        onClose();
                      }}
                      className="text-amber-400 hover:text-amber-300 flex items-center gap-0.5"
                    >
                      <span>Examine</span>
                      <ArrowUpRight className="w-3 h-3" />
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
