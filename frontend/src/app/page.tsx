"use client";

import React, { useState, useEffect } from "react";
import {
  worldIntelligenceItems,
  aiIntelligenceItems,
  financialAssets,
  stockLeadersData,
  alertItems,
  dailyExecutiveBriefing,
} from "@/data/intelligenceData";
import { IntelligenceItem, IntelligenceSection } from "@/types/intelligence";
import { HeaderTerminal } from "@/components/antigravity/HeaderTerminal";
import { LiveTickerRibbon } from "@/components/antigravity/LiveTickerRibbon";
import { DeduplicationBanner } from "@/components/antigravity/DeduplicationBanner";
import { WorldIntelligenceSection } from "@/components/antigravity/WorldIntelligenceSection";
import { AiIntelligenceSection } from "@/components/antigravity/AiIntelligenceSection";
import { FinancialIntelligenceSection } from "@/components/antigravity/FinancialIntelligenceSection";
import { InvestmentIntelligenceSection } from "@/components/antigravity/InvestmentIntelligenceSection";
import { AlertsRiskSection } from "@/components/antigravity/AlertsRiskSection";
import { GlobalHeatmapModal } from "@/components/antigravity/GlobalHeatmapModal";
import { ExecutiveBriefingModal } from "@/components/antigravity/ExecutiveBriefingModal";
import { IntelligenceDetailModal } from "@/components/antigravity/IntelligenceDetailModal";
import { CommandPaletteModal } from "@/components/antigravity/CommandPaletteModal";
import { WatchlistDrawer } from "@/components/antigravity/WatchlistDrawer";
import { soundManager } from "@/lib/soundEffects";

export default function AntigravityDashboard() {
  // Navigation & View States
  const [activeSection, setActiveSection] = useState<IntelligenceSection>("world");
  const [minImpact, setMinImpact] = useState<number>(70);
  const [selectedRegion, setSelectedRegion] = useState<string>("All");

  // Modals & Drawers
  const [isHeatmapOpen, setIsHeatmapOpen] = useState<boolean>(false);
  const [isBriefingOpen, setIsBriefingOpen] = useState<boolean>(false);
  const [isSearchOpen, setIsSearchOpen] = useState<boolean>(false);
  const [isWatchlistOpen, setIsWatchlistOpen] = useState<boolean>(false);

  // Selected Detail Item
  const [selectedDetailItem, setSelectedDetailItem] = useState<IntelligenceItem | null>(null);
  const [selectedFinancialSymbol, setSelectedFinancialSymbol] = useState<string>("SPX");
  const [targetHeatmapCoords, setTargetHeatmapCoords] = useState<{ x: number; y: number; locationName: string } | null>(null);

  // Watchlist Items
  const [watchlist, setWatchlist] = useState<IntelligenceItem[]>([
    worldIntelligenceItems[0],
    aiIntelligenceItems[0],
  ]);

  // Global Keyboard Navigation Shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (
        document.activeElement?.tagName === "INPUT" ||
        document.activeElement?.tagName === "TEXTAREA"
      ) {
        return;
      }

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setIsSearchOpen(true);
      } else if (e.key === "/") {
        e.preventDefault();
        setIsSearchOpen(true);
      } else if (e.key === "1") {
        setActiveSection("world");
        soundManager.playClick();
      } else if (e.key === "2") {
        setActiveSection("ai");
        soundManager.playClick();
      } else if (e.key === "3") {
        setActiveSection("investment");
        soundManager.playClick();
      } else if (e.key === "4") {
        setActiveSection("financial");
        soundManager.playClick();
      } else if (e.key === "5") {
        setActiveSection("alerts");
        soundManager.playClick();
      } else if (e.key.toLowerCase() === "b") {
        setIsBriefingOpen(true);
        soundManager.playChime();
      } else if (e.key.toLowerCase() === "m") {
        setIsHeatmapOpen(true);
        soundManager.playChime();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  // Watchlist Handlers
  const handleToggleWatchlist = (item: IntelligenceItem) => {
    setWatchlist((prev) => {
      const exists = prev.some((w) => w.id === item.id);
      if (exists) {
        return prev.filter((w) => w.id !== item.id);
      } else {
        return [...prev, item];
      }
    });
  };

  const isWatchlisted = (id: string) => watchlist.some((w) => w.id === id);

  // Filter World items based on minImpact and region
  const filteredWorldItems = worldIntelligenceItems.filter((item) => {
    if (item.impactScore < minImpact) return false;
    if (selectedRegion !== "All" && item.region !== selectedRegion) return false;
    return true;
  });

  // Filter AI items based on minImpact
  const filteredAiItems = aiIntelligenceItems.filter((item) => {
    if (item.impactScore < minImpact) return false;
    return true;
  });

  return (
    <div className="min-h-screen bg-[#030611] text-slate-100 relative overflow-x-hidden selection:bg-cyan-500/20 selection:text-cyan-200">
      {/* Background Ambient Glow Gradients */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-[1600px] h-[500px] bg-gradient-to-b from-cyan-500/10 via-indigo-600/5 to-transparent blur-3xl pointer-events-none" />

      {/* 1. Header Terminal with live IST clock & section pills */}
      <HeaderTerminal
        activeSection={activeSection}
        onSelectSection={(sec) => setActiveSection(sec)}
        onOpenBriefing={() => setIsBriefingOpen(true)}
        onOpenSearch={() => setIsSearchOpen(true)}
        onOpenHeatmap={() => setIsHeatmapOpen(true)}
        onOpenWatchlist={() => setIsWatchlistOpen(true)}
        watchlistCount={watchlist.length}
      />

      {/* 2. Real-Time High-Frequency Live Ticker Ribbon */}
      <LiveTickerRibbon
        onSelectAsset={(symbol) => {
          setSelectedFinancialSymbol(symbol);
          setActiveSection("financial");
        }}
      />

      {/* 3. Main Workspace Area */}
      <main className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-5">
        {/* Simple Deduplication Status & Region/Impact Filters */}
        <DeduplicationBanner
          minImpact={minImpact}
          onMinImpactChange={(val) => setMinImpact(val)}
          selectedRegion={selectedRegion}
          onRegionChange={(val) => setSelectedRegion(val)}
        />

        {/* 4. Active Section Switcher */}
        {activeSection === "world" && (
          <WorldIntelligenceSection
            items={filteredWorldItems}
            onSelectItem={(item) => setSelectedDetailItem(item)}
            onToggleWatchlist={handleToggleWatchlist}
            isWatchlisted={isWatchlisted}
          />
        )}

        {activeSection === "ai" && (
          <AiIntelligenceSection
            items={filteredAiItems}
            onSelectItem={(item) => setSelectedDetailItem(item)}
            onToggleWatchlist={handleToggleWatchlist}
            isWatchlisted={isWatchlisted}
          />
        )}

        {activeSection === "investment" && (
          <InvestmentIntelligenceSection />
        )}

        {activeSection === "financial" && (
          <FinancialIntelligenceSection
            assets={financialAssets}
            initialSymbol={selectedFinancialSymbol}
          />
        )}

        {activeSection === "alerts" && (
          <AlertsRiskSection
            alerts={alertItems}
            onSelectCoordinates={(coords) => {
              setTargetHeatmapCoords(coords);
              setIsHeatmapOpen(true);
            }}
          />
        )}
      </main>

      {/* Simple Footer */}
      <footer className="border-t border-slate-900 bg-[#02040b]/90 py-4 px-6 text-xs font-mono text-slate-500 mt-12">
        <div className="max-w-[1600px] mx-auto flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
          <div className="flex items-center gap-2">
            <span className="font-bold text-slate-300">ANTIGRAVITY INTELLIGENCE</span>
            <span>•</span>
            <span className="text-cyan-400">All Times Calibrated in Indian Standard Time (IST, UTC+5:30)</span>
          </div>
          <div className="text-slate-400 text-[11px]">
            Hotkeys: [1] Top 20 World News [2] AI Updates [3] Investments [4] Financials [5] Threats
          </div>
        </div>
      </footer>

      {/* Modals & Overlays */}
      <GlobalHeatmapModal
        isOpen={isHeatmapOpen}
        onClose={() => setIsHeatmapOpen(false)}
        targetCoords={targetHeatmapCoords}
        onSelectHotspotItem={(id) => {
          const item =
            worldIntelligenceItems.find((w) => w.id === id) ||
            aiIntelligenceItems.find((a) => a.id === id);
          if (item) {
            setSelectedDetailItem(item);
          }
        }}
      />

      <ExecutiveBriefingModal
        isOpen={isBriefingOpen}
        onClose={() => setIsBriefingOpen(false)}
      />

      <IntelligenceDetailModal
        item={selectedDetailItem}
        onClose={() => setSelectedDetailItem(null)}
        onToggleWatchlist={handleToggleWatchlist}
        isWatchlisted={selectedDetailItem ? isWatchlisted(selectedDetailItem.id) : false}
      />

      <CommandPaletteModal
        isOpen={isSearchOpen}
        onClose={() => setIsSearchOpen(false)}
        onSelectItem={(item) => setSelectedDetailItem(item)}
        onSelectFinancialSymbol={(sym) => {
          setSelectedFinancialSymbol(sym);
          setActiveSection("financial");
        }}
      />

      <WatchlistDrawer
        isOpen={isWatchlistOpen}
        onClose={() => setIsWatchlistOpen(false)}
        watchlistItems={watchlist}
        onRemoveItem={(id) => setWatchlist((prev) => prev.filter((w) => w.id !== id))}
        onSelectItem={(item) => setSelectedDetailItem(item)}
      />
    </div>
  );
}
