"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Search,
  Filter,
  Download,
  Clock,
  Eye,
  ShieldAlert,
  ShieldCheck,
  RefreshCw,
  User,
  Bot,
  X,
  Sparkles,
  Radio,
  Cpu,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { API_BASE_URL, APP_NAME } from "@/lib/constants";

interface SecurityEventItem {
  id: string;
  prompt_hash: string;
  verdict: "BLOCKED" | "REDACTED" | "FLAGGED" | "SAFE";
  threat_score: number;
  detected_threats: any;
  latency_ms: number;
  metadata_info?: {
    reasons?: string[];
    user_email?: string;
    model_identifier?: string;
  };
  created_at: string;
}

export default function SecurityEventsPage() {
  const [events, setEvents] = useState<SecurityEventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedVerdict, setSelectedVerdict] = useState<string>("ALL");
  const [inspectedEvent, setInspectedEvent] = useState<SecurityEventItem | null>(null);

  const fetchEvents = async () => {
    setLoading(true);
    try {
      const token =
        typeof window !== "undefined"
          ? localStorage.getItem("sentinel_token") || localStorage.getItem("auth_token")
          : null;

      if (!token) return;

      const res = await fetch(`${API_BASE_URL}/scans/history`, {
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
      });

      if (res.ok) {
        const data = await res.json();
        setEvents(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      console.error("Failed to load security events:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  // Filter events based on search input and selected verdict
  const filteredEvents = events.filter((evt) => {
    const matchesSearch =
      evt.prompt_hash.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (evt.metadata_info?.user_email || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      evt.verdict.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesVerdict =
      selectedVerdict === "ALL" || evt.verdict === selectedVerdict;

    return matchesSearch && matchesVerdict;
  });

  const handleExportJSON = () => {
    const jsonString = `data:text/json;charset=utf-8,${encodeURIComponent(
      JSON.stringify(filteredEvents, null, 2)
    )}`;
    const downloadAnchor = document.createElement("a");
    downloadAnchor.setAttribute("href", jsonString);
    downloadAnchor.setAttribute("download", `nyxata-security-events-${new Date().toISOString().slice(0, 10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-2.5">
              <ShieldAlert className="h-7 w-7 text-cyan-400" />
              <span>Adversarial Events &amp; Telemetry</span>
            </h1>
            <Badge variant="cyan" className="font-mono text-[10px]">
              LIVE LEDGER
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Immutable audit records, threat evaluations, and guardrail verdicts for tenant AI queries.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={fetchEvents}
            disabled={loading}
            className="flex items-center gap-1.5 border-slate-800 bg-slate-900/80 text-slate-300 hover:text-cyan-400"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin text-cyan-400" : ""}`} />
            Refresh
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleExportJSON}
            disabled={filteredEvents.length === 0}
            className="flex items-center gap-1.5 border-slate-800 bg-slate-900/80 text-slate-300 hover:text-white"
          >
            <Download className="h-4 w-4" />
            Export JSON
          </Button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
        <CardContent className="p-4 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <Input
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search by prompt hash, personnel email, or verdict..."
              className="pl-9 bg-slate-950/80 border-slate-800 text-sm focus-visible:ring-cyan-500/50"
            />
          </div>
          <div className="flex items-center gap-1.5 p-1 bg-slate-950 border border-slate-800 rounded-xl">
            {["ALL", "BLOCKED", "REDACTED", "SAFE"].map((v) => (
              <button
                key={v}
                onClick={() => setSelectedVerdict(v)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold font-mono transition-all ${
                  selectedVerdict === v
                    ? "bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-300 border border-cyan-500/30 shadow-sm"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {v}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Security Events Table */}
      <Card className="border-slate-800/80 bg-slate-900/60 backdrop-blur-xl shadow-xl">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-lg text-white">Real-Time Threat Telemetry Stream</CardTitle>
              <CardDescription className="text-xs text-slate-400 mt-0.5">
                Evaluations triggered through {APP_NAME} AI guardrail middleware.
              </CardDescription>
            </div>
            <div className="flex items-center gap-2 text-xs text-slate-400 font-mono">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse shadow-glow-emerald" />
              Stream Online ({filteredEvents.length} Events)
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="py-12 text-center text-sm text-slate-400">
              <RefreshCw className="h-6 w-6 animate-spin mx-auto mb-2 text-cyan-500" />
              Loading security audit stream...
            </div>
          ) : filteredEvents.length === 0 ? (
            <div className="py-12 text-center space-y-3">
              <div className="inline-flex p-3 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 shadow-glow-cyan/20">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h3 className="text-base font-semibold text-slate-200">
                {events.length === 0
                  ? "No Security Events Recorded Yet"
                  : "No Events Matching Your Search"}
              </h3>
              <p className="text-xs text-slate-400 max-w-md mx-auto">
                {events.length === 0
                  ? "When employees send prompts in the AI Sandbox or via API, each query is analyzed and recorded here with cryptographic integrity."
                  : "Try clearing your search query or verdict filter to view recorded telemetry."}
              </p>
              {events.length === 0 && (
                <Button asChild size="sm" variant="gradient" className="mt-2">
                  <Link href="/chat">
                    <Bot className="h-4 w-4 mr-1.5" />
                    Open AI Sandbox
                  </Link>
                </Button>
              )}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-800 hover:bg-transparent">
                    <TableHead className="text-xs text-slate-400">Timestamp</TableHead>
                    <TableHead className="text-xs text-slate-400">Employee</TableHead>
                    <TableHead className="text-xs text-slate-400">Prompt Hash</TableHead>
                    <TableHead className="text-xs text-slate-400">Detected Threat</TableHead>
                    <TableHead className="text-xs text-slate-400">Threat Score</TableHead>
                    <TableHead className="text-xs text-slate-400">Verdict</TableHead>
                    <TableHead className="text-xs text-slate-400">Latency</TableHead>
                    <TableHead className="text-xs text-slate-400 text-right">Inspection</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredEvents.map((event) => {
                    const threats = Array.isArray(event.detected_threats)
                      ? event.detected_threats
                      : [];
                    const threatDescription =
                      threats.length > 0
                        ? threats[0]?.threat_type || threats[0]?.category || "Threat Identified"
                        : "Clean Inference";

                    return (
                      <TableRow key={event.id} className="border-slate-800/60 hover:bg-slate-800/30 transition-colors">
                        <TableCell className="font-mono text-xs text-slate-400 whitespace-nowrap">
                          {new Date(event.created_at).toLocaleString()}
                        </TableCell>
                        <TableCell className="text-xs font-medium text-slate-300">
                          <div className="flex items-center gap-1.5">
                            <User className="h-3.5 w-3.5 text-slate-500" />
                            <span>{event.metadata_info?.user_email || "Authorized Member"}</span>
                          </div>
                        </TableCell>
                        <TableCell className="font-mono text-xs text-cyan-400">
                          {event.prompt_hash.substring(0, 10)}...{event.prompt_hash.substring(event.prompt_hash.length - 4)}
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-1.5">
                            {threats.length > 0 ? (
                              <>
                                <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0" />
                                <span className="text-xs font-medium text-amber-300">
                                  {threatDescription}
                                </span>
                              </>
                            ) : (
                              <>
                                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                                <span className="text-xs text-emerald-400 font-medium">Passed</span>
                              </>
                            )}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2 font-mono text-xs">
                            <span className="text-slate-200">{(event.threat_score * 100).toFixed(0)}%</span>
                            <div className="w-14 h-1.5 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                              <div
                                className={`h-full ${
                                  event.threat_score > 0.8
                                    ? "bg-rose-500"
                                    : event.threat_score > 0.5
                                    ? "bg-amber-500"
                                    : "bg-emerald-500"
                                }`}
                                style={{ width: `${Math.max(5, event.threat_score * 100)}%` }}
                              />
                            </div>
                          </div>
                        </TableCell>
                        <TableCell>
                          {event.verdict === "BLOCKED" && (
                            <Badge variant="danger">BLOCKED</Badge>
                          )}
                          {event.verdict === "REDACTED" && (
                            <Badge variant="amber">REDACTED</Badge>
                          )}
                          {event.verdict === "FLAGGED" && (
                            <Badge variant="secondary">FLAGGED</Badge>
                          )}
                          {event.verdict === "SAFE" && (
                            <Badge variant="emerald">SAFE</Badge>
                          )}
                        </TableCell>
                        <TableCell className="font-mono text-xs text-slate-400">
                          {event.latency_ms}ms
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setInspectedEvent(event)}
                            className="h-7 text-xs flex items-center gap-1 ml-auto text-slate-400 hover:text-cyan-400 hover:bg-cyan-500/10"
                          >
                            <Eye className="h-3.5 w-3.5" />
                            Inspect
                          </Button>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Inspection Modal */}
      {inspectedEvent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-md p-4">
          <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4 shadow-2xl backdrop-blur-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-cyan-400" />
                <h3 className="text-base font-semibold text-white">Event Telemetry Trace</h3>
              </div>
              <button
                onClick={() => setInspectedEvent(null)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Timestamp:</span>
                <span className="font-mono text-slate-200">
                  {new Date(inspectedEvent.created_at).toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Employee Email:</span>
                <span className="font-medium text-slate-200">
                  {inspectedEvent.metadata_info?.user_email || "Authorized Member"}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Prompt SHA-256 Hash:</span>
                <span className="font-mono text-cyan-400 break-all text-[11px]">
                  {inspectedEvent.prompt_hash}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Final Policy Verdict:</span>
                <div>
                  {inspectedEvent.verdict === "BLOCKED" && (
                    <Badge variant="danger">BLOCKED</Badge>
                  )}
                  {inspectedEvent.verdict === "REDACTED" && (
                    <Badge variant="amber">REDACTED</Badge>
                  )}
                  {inspectedEvent.verdict === "SAFE" && (
                    <Badge variant="emerald">SAFE</Badge>
                  )}
                </div>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Threat / Risk Score:</span>
                <span className="font-mono text-slate-200">
                  {(inspectedEvent.threat_score * 100).toFixed(1)}%
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-800/80">
                <span className="text-slate-400">Guardrail Engine Latency:</span>
                <span className="font-mono text-slate-200">{inspectedEvent.latency_ms} ms</span>
              </div>

              {/* Detected threats list */}
              <div className="pt-2">
                <span className="text-slate-400 block mb-1.5 font-mono">Detected Findings &amp; Explanations:</span>
                {Array.isArray(inspectedEvent.detected_threats) &&
                inspectedEvent.detected_threats.length > 0 ? (
                  <div className="space-y-2">
                    {inspectedEvent.detected_threats.map((threat: any, idx: number) => (
                      <div
                        key={idx}
                        className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-[11px]"
                      >
                        <div className="flex items-center justify-between text-amber-300 font-medium font-mono">
                          <span>{threat.threat_type || threat.category}</span>
                          <span>Confidence: {((threat.confidence || 1.0) * 100).toFixed(0)}%</span>
                        </div>
                        {threat.description || threat.reason ? (
                          <p className="text-slate-400 mt-1">
                            {threat.description || threat.reason}
                          </p>
                        ) : null}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-emerald-400 italic">No threats or policy violations detected.</p>
                )}
              </div>
            </div>

            <div className="pt-2 flex justify-end">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setInspectedEvent(null)}
                className="border-slate-800 text-xs"
              >
                Close Trace
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
