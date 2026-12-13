export type IntelligenceSection =
  | "world"
  | "ai"
  | "financial"
  | "investment"
  | "alerts";

export type TrendIndicator =
  | "accelerating"
  | "critical-pivot"
  | "stabilizing"
  | "escalating"
  | "neutral";

export type SourceCredibilityTier =
  | "Tier 1 Wire"
  | "Institutional Research"
  | "Government Filing"
  | "Frontier Lab Report"
  | "Academic / Peer-Reviewed";

export interface ImpactBreakdown {
  geopolitical: number; // 0-25
  economic: number; // 0-25
  techHorizon: number; // 0-20
  credibility: number; // 0-15
  velocity: number; // 0-15
}

export interface WireSource {
  name: string;
  url?: string;
  timestamp: string;
  headline: string;
  reliabilityScore: number; // 0-100
}

export interface IntelligenceItem {
  id: string;
  section: IntelligenceSection;
  category: string;
  title: string;
  subtitle?: string;
  significanceRank: number; // 1-10 or 1-N
  popularityRank: number; // For contrast vs clickbait
  impactScore: number; // 0-100
  impactBreakdown: ImpactBreakdown;
  summary: string[]; // 3-4 bullet executive points
  trendIndicator: TrendIndicator;
  trendValue: string; // e.g. "+24% systemic momentum"
  sourceCredibility: {
    tier: SourceCredibilityTier;
    score: number; // e.g. 99.4
    primarySource: string;
    corroboratingCount: number;
    corroboratingSources: WireSource[];
  };
  risks: string[];
  opportunities: string[];
  actionableInsights: string[];
  affectedSectors: string[];
  keyActors: string[];
  region: "Global" | "North America" | "APAC" | "EMEA" | "LatAm";
  timestamp: string;
  hotspotCoordinates?: { x: number; y: number; name: string }; // percentage coordinates on world map
  tags: string[];
  rawDeduplicatedCount: number;
}

export interface FinancialAsset {
  symbol: string;
  name: string;
  category: "indices" | "commodities" | "forex" | "crypto" | "equities";
  price: number;
  changePercent: number;
  changeValue: number;
  sparkline: number[];
  high24h: number;
  low24h: number;
  volume: string;
  sentiment: "Bullish" | "Bearish" | "Neutral";
  sentimentScore: number; // 0-100
  historicalData: {
    "1D": number[];
    "1W": number[];
    "1M": number[];
    "1Y": number[];
  };
  keyDriver: string;
}

export interface InvestmentThesis {
  id: string;
  ticker: string;
  companyName: string;
  sector: string;
  conviction: "High Alpha" | "Strategic Hold" | "Asymmetric Hedge";
  targetPrice: string;
  currentPrice: string;
  upside: string;
  catalysts: string[];
  headwinds: string[];
  scenarios: {
    bull: { prob: number; target: string; thesis: string };
    base: { prob: number; target: string; thesis: string };
    bear: { prob: number; target: string; thesis: string };
  };
  institutionalSentiment: {
    smartMoneyScore: number; // 0-100
    insiderFlow: "Net Buying" | "Neutral" | "Net Selling";
    hedgeFundBeta: string;
  };
}

export interface AlertItem {
  id: string;
  severity: "CRITICAL" | "ELEVATED" | "GUARDED" | "INFORMATIONAL";
  headline: string;
  detail: string;
  category: "Geopolitical" | "Cyber Warfare" | "Market Volatility" | "Infrastructure" | "Climate / Supply";
  impactScore: number;
  timestamp: string;
  coordinates: { x: number; y: number; locationName: string };
  status: "Active" | "Monitoring" | "Contained";
  recommendedProtocol: string;
}

export interface ExecutiveBriefing {
  date: string;
  title: string;
  version: string;
  globalThreatLevel: "Elevated" | "Severe" | "Guarded";
  macroRegime: string;
  topStrategicTakeaways: string[];
  audioDuration: string;
  transcript: string;
}

export interface GlobalHotspot {
  id: string;
  name: string;
  x: number; // % on SVG map
  y: number; // % on SVG map
  threatLevel: "CRITICAL" | "ELEVATED" | "STABLE";
  summary: string;
  relatedIntelligenceId: string;
}
