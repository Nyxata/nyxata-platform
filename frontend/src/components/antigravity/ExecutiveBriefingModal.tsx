"use client";

import React, { useState, useEffect } from "react";
import { dailyExecutiveBriefing } from "@/data/intelligenceData";
import {
  X,
  Play,
  Pause,
  Volume2,
  Download,
  Copy,
  Check,
  FileText,
  Sparkles,
  ShieldAlert,
  Flame,
  Radio,
} from "lucide-react";
import { soundManager } from "@/lib/soundEffects";

interface ExecutiveBriefingModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ExecutiveBriefingModal: React.FC<ExecutiveBriefingModalProps> = ({
  isOpen,
  onClose,
}) => {
  const briefing = dailyExecutiveBriefing;
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(1.0);
  const [playbackSeconds, setPlaybackSeconds] = useState<number>(0);
  const [copied, setCopied] = useState<boolean>(false);

  // Audio simulation timer
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isPlaying) {
      interval = setInterval(() => {
        setPlaybackSeconds((prev) => {
          if (prev >= 222) { // 3:42 is 222 seconds
            setIsPlaying(false);
            return 0;
          }
          return prev + 1;
        });
      }, 1000 / playbackSpeed);
    }
    return () => clearInterval(interval);
  }, [isPlaying, playbackSpeed]);

  if (!isOpen) return null;

  const togglePlayAudio = () => {
    soundManager.playClick();
    setIsPlaying(!isPlaying);
  };

  const copyBriefing = () => {
    soundManager.playClick();
    const formatted = `# ${briefing.title}
Date: ${briefing.date} | Regime: ${briefing.macroRegime} | Threat: ${briefing.globalThreatLevel}

## Top Strategic Takeaways:
${briefing.topStrategicTakeaways.map((t) => `- ${t}`).join("\n")}

## Full Intelligence Transcript:
${briefing.transcript}
`;
    navigator.clipboard.writeText(formatted);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-xl animate-fadeIn">
      <div className="bg-[#070b16] border border-cyan-500/30 rounded-2xl w-full max-w-4xl overflow-hidden shadow-2xl flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-[#090f20]/90">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2 font-mono">
                {briefing.title}
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/40">
                  {briefing.version}
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                {briefing.date} • Regime: {briefing.macroRegime}
              </p>
            </div>
          </div>

          <button
            onClick={() => {
              soundManager.playClick();
              setIsPlaying(false);
              onClose();
            }}
            className="p-2 rounded-lg border border-slate-800 hover:border-slate-700 text-slate-400 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-6">
          {/* Audio Player Card (Apple / Bloomberg aesthetic) */}
          <div className="p-4 rounded-xl bg-gradient-to-r from-slate-950 via-slate-900 to-slate-950 border border-cyan-500/30 shadow-lg">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                {/* Play Button */}
                <button
                  onClick={togglePlayAudio}
                  className="w-12 h-12 rounded-full bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center text-slate-950 shadow-lg shadow-cyan-500/30 hover:scale-105 transition-transform"
                >
                  {isPlaying ? (
                    <Pause className="w-5 h-5 fill-slate-950" />
                  ) : (
                    <Play className="w-5 h-5 fill-slate-950 ml-0.5" />
                  )}
                </button>

                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono font-bold text-white">
                      AI Audio Intelligence Brief
                    </span>
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-cyan-950 text-cyan-300 border border-cyan-800">
                      Voice: Ava (Strategic Neural Model)
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                    {formatTimer(playbackSeconds)} / {briefing.audioDuration}
                  </div>
                </div>
              </div>

              {/* Audio Waveform Animation & Speed Controls */}
              <div className="flex items-center gap-4">
                {/* Animated Bars */}
                <div className="flex items-end gap-1 h-8 px-2">
                  {[24, 38, 18, 48, 62, 34, 52, 28, 44, 56, 32, 60, 22, 40].map((h, i) => (
                    <div
                      key={i}
                      className={`w-1 rounded-full transition-all duration-150 ${
                        isPlaying ? "bg-cyan-400 animate-pulse" : "bg-slate-700"
                      }`}
                      style={{
                        height: isPlaying ? `${Math.max(20, (h * (playbackSeconds % 5 + 1)) / 3)}%` : "25%",
                      }}
                    />
                  ))}
                </div>

                {/* Speed Toggle */}
                <button
                  onClick={() => {
                    soundManager.playClick();
                    setPlaybackSpeed((prev) => (prev === 1.0 ? 1.25 : prev === 1.25 ? 1.5 : 1.0));
                  }}
                  className="px-2 py-1 rounded bg-slate-800 text-[11px] font-mono text-slate-200 border border-slate-700 hover:text-white"
                >
                  {playbackSpeed}x
                </button>
              </div>
            </div>
          </div>

          {/* Key Strategic Takeaways Box (Notion-style highlight callout) */}
          <div className="p-5 rounded-xl bg-cyan-950/20 border border-cyan-500/30">
            <div className="flex items-center gap-2 text-cyan-400 font-bold font-mono text-xs mb-3">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <span>CORE DECISION-MAKER DIRECTIVES</span>
            </div>
            <div className="space-y-2.5 text-xs text-slate-200 leading-relaxed font-sans">
              {briefing.topStrategicTakeaways.map((takeaway, idx) => (
                <div key={idx} className="flex items-start gap-2.5">
                  <span className="text-cyan-400 font-bold font-mono shrink-0">0{idx + 1}.</span>
                  <span>{takeaway}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Full Briefing Transcript */}
          <div className="p-5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3 font-sans text-xs">
            <div className="flex items-center justify-between text-xs font-mono text-slate-400 border-b border-slate-800 pb-2">
              <span className="font-bold text-slate-200">VERBATIM TELEMETRY TRANSCRIPT:</span>
              <span>SYNTHESIZED AT 06:00 UTC</span>
            </div>
            <p className="text-slate-300 leading-relaxed whitespace-pre-line text-sm">
              {briefing.transcript}
            </p>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 border-t border-slate-800 bg-[#090f20]/90 flex items-center justify-between font-mono text-xs">
          <span className="text-slate-500 text-[11px]">
            CLASSIFICATION: UNCLASSIFIED // PROPRIETARY ANTIGRAVITY FEED
          </span>

          <div className="flex items-center gap-2">
            <button
              onClick={copyBriefing}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-800 hover:border-slate-700 bg-slate-900 text-slate-300 hover:text-white transition-colors"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? "Copied" : "Copy Briefing"}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
