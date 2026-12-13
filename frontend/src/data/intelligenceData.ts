import {
  IntelligenceItem,
  FinancialAsset,
  InvestmentThesis,
  AlertItem,
  ExecutiveBriefing,
  GlobalHotspot,
} from "@/types/intelligence";

// ==========================================
// 1. WORLD INTELLIGENCE (TOP 20 WORLDWIDE NEWS RANKED BY IMPACT)
// ==========================================
export const worldIntelligenceItems: IntelligenceItem[] = [
  {
    id: "world-1",
    section: "world",
    category: "Semiconductors",
    title: "Trilateral High-NA EUV Lithography Pact Allocates Sub-2nm Foundries",
    subtitle: "US, Netherlands, and Japan establish coordinated export controls and priority fab deliveries",
    significanceRank: 1,
    popularityRank: 18,
    impactScore: 98,
    impactBreakdown: { geopolitical: 25, economic: 25, techHorizon: 20, credibility: 14, velocity: 14 },
    summary: [
      "Washington, The Hague, and Tokyo formalize export licenses for sub-2nm High-NA EUV machines.",
      "Secures priority tool deliveries to TSMC (Arizona/Kumamoto) and Intel (Ohio) through 2028.",
      "Triggers a $420B global realignment in next-generation aerospace and neural accelerator fabrication."
    ],
    trendIndicator: "accelerating",
    trendValue: "+38% supply chain pivot",
    sourceCredibility: {
      tier: "Tier 1 Wire",
      score: 99.4,
      primarySource: "Reuters Global Strategic Desk",
      corroboratingCount: 14,
      corroboratingSources: [
        { name: "Reuters", headline: "US-Allied Chip Accord Finalized for Sub-2nm Tooling", timestamp: "18m ago (IST)", reliabilityScore: 99 },
        { name: "Financial Times", headline: "ASML Export Framework Harmonized Across G7 Partners", timestamp: "35m ago (IST)", reliabilityScore: 98 },
        { name: "Nikkei Asia", headline: "Tokyo Electron and Dutch Foundries Align on Dual-Use Quotas", timestamp: "50m ago (IST)", reliabilityScore: 97 }
      ]
    },
    risks: ["Capex inflation for tier-2 fab operators", "Retaliatory critical mineral curbs on gallium and germanium"],
    opportunities: ["Multi-year order books for optics monopolies", "Surge in advanced 3D chiplet packaging demand"],
    actionableInsights: ["Lock in long-term 2nm wafer starts with guaranteed dual-sourcing clauses."],
    affectedSectors: ["Semiconductors", "Defense Electronics", "Cloud Computing"],
    keyActors: ["ASML", "TSMC", "Tokyo Electron", "US Dept of Commerce"],
    region: "Global",
    timestamp: "18m ago (IST)",
    tags: ["Lithography", "Semiconductors", "SupplyChain", "High-NA"],
    rawDeduplicatedCount: 19
  },
  {
    id: "world-2",
    section: "world",
    category: "Maritime Trade",
    title: "Red Sea & Malacca Rerouting Diverts 18% of Global Container Shipments",
    subtitle: "Liner operators shift Asia-Europe traffic permanently around Cape of Good Hope",
    significanceRank: 2,
    popularityRank: 7,
    impactScore: 95,
    impactBreakdown: { geopolitical: 24, economic: 24, techHorizon: 17, credibility: 15, velocity: 15 },
    summary: [
      "Over 42% of Asia-to-Europe container ships permanently add 10-14 days sailing around Southern Africa.",
      "Maritime war risk insurance rates stabilize at 3.5x historical baselines, setting a floor on container spot pricing.",
      "Bunkering hubs in Singapore and Rotterdam report record marine fuel demand amidst extended routes."
    ],
    trendIndicator: "escalating",
    trendValue: "+22% freight rate pressure",
    sourceCredibility: {
      tier: "Tier 1 Wire",
      score: 98.7,
      primarySource: "Lloyd's List Intelligence & AP",
      corroboratingCount: 18,
      corroboratingSources: [
        { name: "Lloyd's List", headline: "Container Fleet Anchors Cape Route as Structural Reality", timestamp: "40m ago (IST)", reliabilityScore: 99 },
        { name: "Associated Press", headline: "Naval Coalition Broadens Escort Perimeter in Bab-el-Mandeb", timestamp: "1h ago (IST)", reliabilityScore: 98 }
      ]
    },
    risks: ["Port congestion in West Mediterranean hubs", "Working capital strain on inventory-lean manufacturers"],
    opportunities: ["Strong earnings revisions for oceanic carriers with modern dual-fuel scrubber fleets"],
    actionableInsights: ["Increase safety inventory buffers from Just-in-Time to minimum 45-day cycle stocks."],
    affectedSectors: ["Maritime Shipping", "Automotive", "Retail"],
    keyActors: ["Maersk", "CMA CGM", "MSC", "Suez Canal Authority"],
    region: "EMEA",
    timestamp: "42m ago (IST)",
    tags: ["Shipping", "RedSea", "Trade", "Logistics"],
    rawDeduplicatedCount: 26
  },
  {
    id: "world-3",
    section: "world",
    category: "Energy & Currency",
    title: "Non-USD Bilateral Energy Settlements Cross 29% of Global Seaborne Crude",
    subtitle: "Bilateral currency baskets and digital clearing channels expand across Asia and the Gulf",
    significanceRank: 3,
    popularityRank: 14,
    impactScore: 93,
    impactBreakdown: { geopolitical: 24, economic: 25, techHorizon: 15, credibility: 15, velocity: 14 },
    summary: [
      "Bilateral non-USD settlements for crude and LNG across Asian and Gulf energy trades top $380B annualized.",
      "Central banks expand local-currency swap lines and multi-currency digital ledger settlement corridors.",
      "Physical gold accumulation by global central banks hits a 50-year high as sovereign reserve diversification broadens."
    ],
    trendIndicator: "critical-pivot",
    trendValue: "+11.4% de-dollarization delta",
    sourceCredibility: {
      tier: "Institutional Research",
      score: 97.9,
      primarySource: "Bank for International Settlements (BIS)",
      corroboratingCount: 11,
      corroboratingSources: [
        { name: "BIS Bulletin", headline: "Cross-Border FX Reserve Diversification and Digital Multi-CBDC Hubs", timestamp: "2h ago (IST)", reliabilityScore: 99 }
      ]
    },
    risks: ["Liquidity fragmentation in traditional dollar-clearing channels", "Foreign exchange mismatch traps"],
    opportunities: ["Multi-year structural bull run in physical Gold and sovereign reserve assets"],
    actionableInsights: ["Diversify corporate treasury holdings into gold and cross-currency liquidity backstops."],
    affectedSectors: ["Banking", "Commodities", "Precious Metals"],
    keyActors: ["PBoC", "Saudi Aramco", "RBI", "Federal Reserve", "BIS"],
    region: "APAC",
    timestamp: "1h ago (IST)",
    tags: ["DeDollarization", "Energy", "Gold", "Currencies"],
    rawDeduplicatedCount: 15
  },
  {
    id: "world-4",
    section: "world",
    category: "Power Grid",
    title: "Pan-European Sovereign Grid Resilience Accord Fast-Tracks €88B Subsea Interconnectors",
    subtitle: "High-voltage direct current cables connect North Sea wind farms directly to continental hubs",
    significanceRank: 4,
    popularityRank: 29,
    impactScore: 91,
    impactBreakdown: { geopolitical: 22, economic: 23, techHorizon: 18, credibility: 14, velocity: 14 },
    summary: [
      "Ten European transmission operators finalize contracts for a high-voltage direct current (HVDC) North Sea backbone.",
      "Mandates synchronized cyber-hardening of electrical supervisory SCADA controls against hostile intrusion.",
      "Integrates massive synchronous condenser stations to maintain rotational inertia as coal plants retire."
    ],
    trendIndicator: "accelerating",
    trendValue: "+19.2% transmission capex",
    sourceCredibility: {
      tier: "Government Filing",
      score: 98.2,
      primarySource: "ENTSO-E Official Briefing",
      corroboratingCount: 9,
      corroboratingSources: [
        { name: "ENTSO-E", headline: "Ten-Year Network Plan Accelerated with Grid Security Addendum", timestamp: "2h ago (IST)", reliabilityScore: 99 }
      ]
    },
    risks: ["48-month lead times on specialized subsea HVDC cabling", "Physical seabed sabotage vulnerabilities"],
    opportunities: ["Multi-year capital supercycle for grid equipment giants like Siemens Energy and Prysmian"],
    actionableInsights: ["Overweight transmission equipment monopolies with multi-year order backlogs."],
    affectedSectors: ["Utilities", "Renewable Energy", "Electrical Equipment"],
    keyActors: ["National Grid", "TenneT", "RTE", "Siemens Energy"],
    region: "EMEA",
    timestamp: "2h ago (IST)",
    tags: ["PowerGrid", "HVDC", "CleanEnergy", "Infrastructure"],
    rawDeduplicatedCount: 12
  },
  {
    id: "world-5",
    section: "world",
    category: "Critical Minerals",
    title: "Western Heavy Rare Earth Refinement Breaks 15% Domestic Independence Threshold",
    subtitle: "Commercial separation plants in Texas and Western Australia achieve steady-state Dysprosium yields",
    significanceRank: 5,
    popularityRank: 33,
    impactScore: 89,
    impactBreakdown: { geopolitical: 23, economic: 22, techHorizon: 16, credibility: 14, velocity: 14 },
    summary: [
      "Commercial separation of Dysprosium and Terbium outside East Asia reaches steady industrial volumes.",
      "Backed by $1.2B in US Defense Production Act Title III grants to secure permanent magnet feedstock.",
      "Insulates aerospace actuators, EV traction motors, and defense radar systems from single-source embargoes."
    ],
    trendIndicator: "stabilizing",
    trendValue: "+14.6% non-monopoly supply",
    sourceCredibility: {
      tier: "Institutional Research",
      score: 97.4,
      primarySource: "US Geological Survey & IEA",
      corroboratingCount: 10,
      corroboratingSources: [
        { name: "USGS", headline: "Heavy Rare Earth Commercial Separation Milestone Achieved", timestamp: "3h ago (IST)", reliabilityScore: 98 }
      ]
    },
    risks: ["Price dumping by legacy dominant refiners", "Stringent thorium byproduct permitting timelines"],
    opportunities: ["Government-backed price floor contracts for difference insulating Western refiners"],
    actionableInsights: ["Verify non-embargoed permanent magnet provenance across defense and EV tiers."],
    affectedSectors: ["Mining", "Aerospace & Defense", "Automotive"],
    keyActors: ["MP Materials", "Lynas Rare Earths", "US DoD", "Iluka Resources"],
    region: "North America",
    timestamp: "3h ago (IST)",
    tags: ["RareEarths", "CriticalMinerals", "DefenseSupply"],
    rawDeduplicatedCount: 11
  },
  {
    id: "world-6",
    section: "world",
    category: "Subsea Defense",
    title: "Trans-Oceanic Subsea Fiber Cables Mandate Post-Quantum Cryptography & Naval AUV Patrols",
    subtitle: "Hyperscalers and maritime commands deploy acoustic sensors and NIST quantum-resistant standards",
    significanceRank: 6,
    popularityRank: 41,
    impactScore: 87,
    impactBreakdown: { geopolitical: 21, economic: 21, techHorizon: 19, credibility: 13, velocity: 13 },
    summary: [
      "Major cloud hyperscalers partner with naval forces to deploy autonomous seabed gliders along 80,000 km of data cables.",
      "Enforces NIST post-quantum cryptographic standards (FIPS 203/204) across all transatlantic trunk lines by 2027.",
      "Mitigates state-sponsored 'harvest now, decrypt later' signals intelligence operations."
    ],
    trendIndicator: "accelerating",
    trendValue: "+42% post-quantum readiness",
    sourceCredibility: {
      tier: "Government Filing",
      score: 98.0,
      primarySource: "CISA & NATO Maritime Infrastructure Command",
      corroboratingCount: 8,
      corroboratingSources: [
        { name: "CISA", headline: "Quantum-Resistant Cryptography Timelines for Critical Infrastructure", timestamp: "4h ago (IST)", reliabilityScore: 99 }
      ]
    },
    risks: ["Latency overhead during early hybrid post-quantum handshakes", "Landing station physical vulnerability"],
    opportunities: ["Rapid expansion of unmanned underwater vehicle (UUV) manufacturing contracts"],
    actionableInsights: ["Audit cryptographic key algorithms across all cross-border API endpoints."],
    affectedSectors: ["Cybersecurity", "Telecommunications", "Cloud Infrastructure"],
    keyActors: ["Cisco", "SubCom", "Palo Alto Networks", "NATO"],
    region: "Global",
    timestamp: "4h ago (IST)",
    tags: ["SubseaCables", "Cybersecurity", "QuantumCrypto"],
    rawDeduplicatedCount: 14
  },
  {
    id: "world-7",
    section: "world",
    category: "Sovereign Debt",
    title: "G7 Governments Face $7.4 Trillion Bond Refinancing Wave Amid Central Bank QT",
    subtitle: "Yield curves steepen as term premia rises to absorb unprecedented debt rollover volumes",
    significanceRank: 7,
    popularityRank: 12,
    impactScore: 86,
    impactBreakdown: { geopolitical: 19, economic: 25, techHorizon: 12, credibility: 15, velocity: 15 },
    summary: [
      "G7 governments must refinance $7.4 trillion in sovereign paper over the next 12 months.",
      "Simultaneous quantitative tightening by the Fed and ECB reduces the buyer of last resort bid.",
      "Primary dealers demand higher term premiums to absorb continuous multi-hundred-billion auction cycles."
    ],
    trendIndicator: "escalating",
    trendValue: "+18 bps auction tail risk",
    sourceCredibility: {
      tier: "Institutional Research",
      score: 99.1,
      primarySource: "IMF Global Financial Stability Report",
      corroboratingCount: 16,
      corroboratingSources: [
        { name: "IMF", headline: "Fiscal Deficits and Sovereign Debt Issuance Absorptive Capacity", timestamp: "4h ago (IST)", reliabilityScore: 99 }
      ]
    },
    risks: ["Higher risk-free rates crowding out private corporate capital expenditure", "Spike in public interest expense"],
    opportunities: ["Generational yields on short-duration high-grade government paper"],
    actionableInsights: ["Barbell fixed-income portfolios with ultra-short bills and select opportunistic duration."],
    affectedSectors: ["Sovereign Debt", "Banking", "Asset Management"],
    keyActors: ["US Treasury", "Federal Reserve", "ECB", "Bank of Japan"],
    region: "Global",
    timestamp: "5h ago (IST)",
    tags: ["DebtWall", "Bonds", "YieldCurve", "Treasuries"],
    rawDeduplicatedCount: 22
  },
  {
    id: "world-8",
    section: "world",
    category: "Space Infrastructure",
    title: "Low Earth Orbit Mega-Constellations Exceed 18,000 Active Satellites",
    subtitle: "UN and international space agencies initiate automated collision-avoidance telemetry standards",
    significanceRank: 8,
    popularityRank: 22,
    impactScore: 84,
    impactBreakdown: { geopolitical: 22, economic: 19, techHorizon: 20, credibility: 12, velocity: 11 },
    summary: [
      "Active satellites in LEO surpass 18,000, triggering over 2,400 automated orbital conjunction maneuvers daily.",
      "Commercial operators adopt optical laser cross-links to avoid jammed RF bands over disputed territories.",
      "Defense agencies step up radar tracking of space debris to prevent cascading debris chain reactions."
    ],
    trendIndicator: "neutral",
    trendValue: "+31% collision hazard events",
    sourceCredibility: {
      tier: "Academic / Peer-Reviewed",
      score: 96.5,
      primarySource: "European Space Agency (ESA)",
      corroboratingCount: 7,
      corroboratingSources: [
        { name: "ESA Debris Office", headline: "Annual Conjunction Assessment Report", timestamp: "5h ago (IST)", reliabilityScore: 98 }
      ]
    },
    risks: ["Kessler syndrome risk in 550-650km orbital shells", "Ground astronomy radio frequency degradation"],
    opportunities: ["Surging demand for space debris de-orbiting tugs and optical laser cross-link payloads"],
    actionableInsights: ["Require optical laser links on all newly contracted commercial satellite payloads."],
    affectedSectors: ["Aerospace & Defense", "Satellite Communications"],
    keyActors: ["SpaceX Starlink", "US Space Force", "ESA", "Amazon Kuiper"],
    region: "Global",
    timestamp: "6h ago (IST)",
    tags: ["Space", "Starlink", "LEO", "Satellite"],
    rawDeduplicatedCount: 16
  },
  {
    id: "world-9",
    section: "world",
    category: "Food Security",
    title: "Strategic Fertilizer Reserves & Green Ammonia Plants Cushion Global Crop Yields",
    subtitle: "Synthetic Haber-Bosch green hydrogen facilities decouple fertilizer from volatile natural gas",
    significanceRank: 9,
    popularityRank: 48,
    impactScore: 83,
    impactBreakdown: { geopolitical: 21, economic: 22, techHorizon: 15, credibility: 13, velocity: 12 },
    summary: [
      "Major grain producers (India, US, Brazil) institute strategic reserves of purified phosphoric acid and potash.",
      "The world's first gigawatt-scale green ammonia electrolysis plants begin commercial operations in Norway.",
      "Decouples synthetic agricultural nitrogen fertilizer production from Eurasian pipeline natural gas swings."
    ],
    trendIndicator: "stabilizing",
    trendValue: "-8.4% fertilizer volatility",
    sourceCredibility: {
      tier: "Institutional Research",
      score: 97.2,
      primarySource: "UN Food and Agriculture Organization (FAO)",
      corroboratingCount: 9,
      corroboratingSources: [
        { name: "FAO", headline: "Global Fertilizer Index Shows Supply Decoupling", timestamp: "6h ago (IST)", reliabilityScore: 98 }
      ]
    },
    risks: ["Green hydrogen initial capital cost hurdles", "Severe localized fertilizer shortages in vulnerable regions"],
    opportunities: ["Premium margins for low-carbon fertilizers exempt from EU Carbon Border Adjustment taxes"],
    actionableInsights: ["Secure long-term contracts with green ammonia producers to avoid carbon border tariffs."],
    affectedSectors: ["Agriculture", "Specialty Chemicals", "Clean Energy"],
    keyActors: ["Nutrien", "Mosaic", "Yara International", "OCP Group"],
    region: "Global",
    timestamp: "7h ago (IST)",
    tags: ["Agriculture", "FoodSecurity", "GreenAmmonia"],
    rawDeduplicatedCount: 13
  },
  {
    id: "world-10",
    section: "world",
    category: "Water Resources",
    title: "Satellite Sensor Telemetry Integrates Indus & Mekong River Basin Hydrology Treaties",
    subtitle: "Real-time dam discharge telemetry mitigates seasonal drought blackouts for 450M downstream residents",
    significanceRank: 10,
    popularityRank: 54,
    impactScore: 81,
    impactBreakdown: { geopolitical: 22, economic: 19, techHorizon: 14, credibility: 14, velocity: 12 },
    summary: [
      "Riparian nations in Southeast and South Asia deploy shared satellite radar arrays to verify reservoir water releases.",
      "Coordinates dam discharge optimization to preserve dry-season agricultural irrigation for delta farmlands.",
      "Prevents cascading food security and regional power grid blackouts across 450 million downstream citizens."
    ],
    trendIndicator: "stabilizing",
    trendValue: "+16.8% sensor coverage",
    sourceCredibility: {
      tier: "Institutional Research",
      score: 96.8,
      primarySource: "Mekong River Commission & World Bank",
      corroboratingCount: 8,
      corroboratingSources: [
        { name: "World Bank", headline: "Hydrological Cooperation in Changing Climate Regimes", timestamp: "7h ago (IST)", reliabilityScore: 97 }
      ]
    },
    risks: ["Upstream unilateral storage retention during extreme droughts", "Downstream sediment starvation"],
    opportunities: ["High adoption for synthetic aperture radar (SAR) commercial water monitoring"],
    actionableInsights: ["Diversify regional power generation away from single-river hydro dependency."],
    affectedSectors: ["Utilities", "Water Infrastructure", "Agriculture"],
    keyActors: ["World Bank", "Mekong River Commission", "Asian Development Bank"],
    region: "APAC",
    timestamp: "8h ago (IST)",
    tags: ["WaterSecurity", "Drought", "Hydroelectric"],
    rawDeduplicatedCount: 17
  },
  {
    id: "world-11",
    section: "world",
    category: "Geopolitics",
    title: "India-Middle East-Europe Economic Corridor (IMEC) Greenlights Rail & Hydrogen Pipe Contracts",
    subtitle: "Strategic intermodal transit route begins phase-1 port container terminal upgrades in Gujarat and UAE",
    significanceRank: 11,
    popularityRank: 16,
    impactScore: 80,
    impactBreakdown: { geopolitical: 22, economic: 22, techHorizon: 14, credibility: 12, velocity: 10 },
    summary: [
      "Phase-1 civil contracts awarded for automated deep-water container berths at Mundra and Jebel Ali.",
      "Includes plans for high-capacity subsea green hydrogen and electricity cables connecting South Asia to the Mediterranean.",
      "Cuts shipping transit times between Mumbai and European distribution hubs by an estimated 40%."
    ],
    trendIndicator: "accelerating",
    trendValue: "+40% transit efficiency target",
    sourceCredibility: { tier: "Tier 1 Wire", score: 97.1, primarySource: "Reuters Trade & Logistics", corroboratingCount: 8, corroboratingSources: [{ name: "Reuters", headline: "IMEC Infrastructure Working Group Approves Phase-1 Port Upgrades", timestamp: "8h ago (IST)", reliabilityScore: 98 }] },
    risks: ["Regional geopolitical instability along Middle Eastern land corridors", "Multi-jurisdiction customs harmonization"],
    opportunities: ["Massive logistics and industrial park investments along Indian and Gulf coastal nodes"],
    actionableInsights: ["Position logistics warehousing assets near Mundra, Kandla, and Jebel Ali port zones."],
    affectedSectors: ["Logistics", "Rail Infrastructure", "Hydrogen"],
    keyActors: ["Adani Ports", "DP World", "Indian Railways", "European Commission"],
    region: "APAC",
    timestamp: "8h ago (IST)",
    tags: ["IMEC", "TradeCorridors", "India", "MiddleEast"],
    rawDeduplicatedCount: 12
  },
  {
    id: "world-12",
    section: "world",
    category: "Nuclear Energy",
    title: "Global Nuclear Alliance Mandates 3x Nuclear Capacity Expansion by 2050",
    subtitle: "28 nations pledge streamlined approvals for gigawatt reactors and factory-fabricated SMRs",
    significanceRank: 12,
    popularityRank: 24,
    impactScore: 79,
    impactBreakdown: { geopolitical: 20, economic: 22, techHorizon: 18, credibility: 11, velocity: 8 },
    summary: [
      "Signatory nations commit to tripling operational nuclear fission capacity to meet zero-carbon baseload demand.",
      "Fast-tracks standard type certifications for Small Modular Reactors (SMRs) co-located near industrial centers.",
      "Spurs utility-grade power purchase agreements from AI hyperscalers requiring 24/7 continuous clean energy."
    ],
    trendIndicator: "accelerating",
    trendValue: "+300% 2050 nuclear target",
    sourceCredibility: { tier: "Institutional Research", score: 98.0, primarySource: "International Atomic Energy Agency (IAEA)", corroboratingCount: 11, corroboratingSources: [{ name: "IAEA", headline: "Nuclear Energy Summit Adopts Binding Declaration on Capacity Tripling", timestamp: "9h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Nuclear fuel enrichment bottlenecks", "Supply chain lead times on heavy reactor pressure vessels"],
    opportunities: ["Long-term secular bull cycle for uranium miners and reactor servicing contractors"],
    actionableInsights: ["Invest in Western uranium enrichment and reactor component manufacturers."],
    affectedSectors: ["Nuclear Energy", "Utilities", "Uranium Mining"],
    keyActors: ["IAEA", "Westinghouse", "Cameco", "Constellation Energy", "EDF"],
    region: "Global",
    timestamp: "9h ago (IST)",
    tags: ["NuclearPower", "SMR", "CleanEnergy", "Uranium"],
    rawDeduplicatedCount: 18
  },
  {
    id: "world-13",
    section: "world",
    category: "Cyber Warfare",
    title: "Global Critical Infrastructure Targeted by Distributed Operational Technology (OT) Malware",
    subtitle: "Coordinated advisory alerts water, oil pipeline, and power substation operators to firmware backdoors",
    significanceRank: 13,
    popularityRank: 9,
    impactScore: 78,
    impactBreakdown: { geopolitical: 21, economic: 18, techHorizon: 18, credibility: 13, velocity: 8 },
    summary: [
      "Joint cybersecurity alert warns that state-sponsored APT groups have prepositioned stealth access inside industrial PLCs.",
      "Targeted entities include regional municipal water filtration plants, pipeline compressor stations, and electrical substations.",
      "Requires critical utilities to implement manual air-gapped physical disconnect switches on emergency shutoffs."
    ],
    trendIndicator: "escalating",
    trendValue: "+65% OT scanning attempts",
    sourceCredibility: { tier: "Government Filing", score: 99.0, primarySource: "CISA & CERT-In Joint Advisory", corroboratingCount: 10, corroboratingSources: [{ name: "CISA", headline: "Advisory on Living-off-the-Land Techniques in Critical Operational Technology", timestamp: "9h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Potential localized disruptions to municipal utility services", "High legacy equipment upgrade costs"],
    opportunities: ["Rapid growth for operational technology (OT) zero-trust network monitoring platforms"],
    actionableInsights: ["Enforce hardware air-gaps and physically isolated backup systems across all critical SCADA assets."],
    affectedSectors: ["Cybersecurity", "Utilities", "Public Infrastructure"],
    keyActors: ["CISA", "CERT-In", "Dragos", "Claroty", "Siemens"],
    region: "Global",
    timestamp: "10h ago (IST)",
    tags: ["CyberSecurity", "OT", "CriticalInfrastructure", "Malware"],
    rawDeduplicatedCount: 14
  },
  {
    id: "world-14",
    section: "world",
    category: "Aviation & Logistics",
    title: "Sustainable Aviation Fuel (SAF) Mandate Takes Effect Across Major Hub Airports",
    subtitle: "Airlines must blend 2% SAF starting 2025, scaling to 6% by 2030 across European and Asian gateways",
    significanceRank: 14,
    popularityRank: 38,
    impactScore: 77,
    impactBreakdown: { geopolitical: 17, economic: 20, techHorizon: 17, credibility: 12, velocity: 11 },
    summary: [
      "Commercial flights departing EU and select Asian international hubs must blend certified low-carbon synthetic kerosene.",
      "Current SAF production capacity meets only 40% of mandated 2026 airline fuel requirements, driving premium fuel surcharges.",
      "Energy majors repurpose hydrotreated vegetable oil (HVO) refineries to produce aviation-grade bio-kerosene."
    ],
    trendIndicator: "accelerating",
    trendValue: "+3.2x SAF price spread",
    sourceCredibility: { tier: "Institutional Research", score: 96.5, primarySource: "IATA Aviation Outlook", corroboratingCount: 7, corroboratingSources: [{ name: "IATA", headline: "SAF Production Deficit Challenges Regulatory Compliance Schedules", timestamp: "10h ago (IST)", reliabilityScore: 97 }] },
    risks: ["Jet fuel cost inflation passed directly to international passenger ticket prices", "Feedstock competition with biodiesel"],
    opportunities: ["Substantial profit margins for waste-to-fuel and alcohol-to-jet processing plant operators"],
    actionableInsights: ["Airlines must secure multi-year fixed offtake agreements with certified SAF producers."],
    affectedSectors: ["Aviation", "Renewable Fuels", "Refining"],
    keyActors: ["IATA", "Neste", "TotalEnergies", "Boeing", "Airbus"],
    region: "Global",
    timestamp: "10h ago (IST)",
    tags: ["SAF", "Aviation", "Biofuels", "EnergyTransition"],
    rawDeduplicatedCount: 10
  },
  {
    id: "world-15",
    section: "world",
    category: "Latin America Resources",
    title: "Lithium Triangle Nations (Chile, Argentina, Bolivia) Coordinate Direct Extraction Quotas",
    subtitle: "Tri-nation working group sets environmental standards and limits evaporation pond brine extraction",
    significanceRank: 15,
    popularityRank: 35,
    impactScore: 76,
    impactBreakdown: { geopolitical: 20, economic: 21, techHorizon: 15, credibility: 11, velocity: 9 },
    summary: [
      "South American lithium producers mandate Direct Lithium Extraction (DLE) technologies to cut water consumption by 85%.",
      "Sets minimum domestic refining thresholds before raw battery-grade lithium carbonate can be exported.",
      "Reduces structural battery raw material supply volatility while protecting delicate Atacama and Uyuni salt flat ecosystems."
    ],
    trendIndicator: "stabilizing",
    trendValue: "+85% water recovery standard",
    sourceCredibility: { tier: "Institutional Research", score: 96.2, primarySource: "ECLAC Natural Resources Division", corroboratingCount: 6, corroboratingSources: [{ name: "ECLAC", headline: "South American Lithium Governance and Value-Add Industrialization", timestamp: "11h ago (IST)", reliabilityScore: 97 }] },
    risks: ["Capex execution hurdles during early commercial DLE scaling", "Shifting concession terms for foreign miners"],
    opportunities: ["Rapid commercialization for direct adsorption and nanofiltration extraction tech providers"],
    actionableInsights: ["Prioritize battery cell makers with contracted DLE supply chains over legacy evaporation operators."],
    affectedSectors: ["Battery Metals", "Mining", "Electric Vehicles"],
    keyActors: ["SQM", "Albemarle", "Arcadium Lithium", "Chilean Mining Ministry"],
    region: "LatAm",
    timestamp: "11h ago (IST)",
    tags: ["Lithium", "Batteries", "Mining", "DLE"],
    rawDeduplicatedCount: 9
  },
  {
    id: "world-16",
    section: "world",
    category: "Arctic Logistics",
    title: "Northern Sea Route Commercial Transits Cross Record Tonnage Amid Ice Melt",
    subtitle: "Non-ice-class container vessels navigate trans-Arctic passage, shaving 18 days off East Asia to Europe transit",
    significanceRank: 16,
    popularityRank: 27,
    impactScore: 75,
    impactBreakdown: { geopolitical: 21, economic: 18, techHorizon: 14, credibility: 12, velocity: 10 },
    summary: [
      "Over 3.8 million tonnes of containerized and bulk cargo navigated the Northern Sea Route during the summer-autumn window.",
      "Saves up to 18 days compared to the Suez Canal route and avoids maritime conflict zones in the Red Sea and Malacca.",
      "Prompts coastal states to upgrade icebreaker rescue stations and satellite navigational beacon coverage."
    ],
    trendIndicator: "accelerating",
    trendValue: "+34% seasonal freight volume",
    sourceCredibility: { tier: "Academic / Peer-Reviewed", score: 95.8, primarySource: "Arctic Institute & Polar Research Board", corroboratingCount: 7, corroboratingSources: [{ name: "Arctic Institute", headline: "Commercial Shipping Volumes on the High North Maritime Axis Reach All-Time High", timestamp: "11h ago (IST)", reliabilityScore: 96 }] },
    risks: ["Harsh environmental conditions with limited search-and-rescue infrastructure", "Extreme geopolitical surveillance friction"],
    opportunities: ["Massive logistics efficiency for bulk cargo and LNG exports between East Asia and Northern Europe"],
    actionableInsights: ["Evaluate seasonal bulk charter routes through high-latitude waters to bypass southern chokepoints."],
    affectedSectors: ["Maritime Shipping", "Energy Logistics"],
    keyActors: ["Rosatomflot", "Cosco Shipping", "Arctic Council"],
    region: "Global",
    timestamp: "12h ago (IST)",
    tags: ["Arctic", "Shipping", "NorthernSeaRoute", "Trade"],
    rawDeduplicatedCount: 11
  },
  {
    id: "world-17",
    section: "world",
    category: "Biotech & Pandemic",
    title: "WHO Finalizes Global Pathogen Sequence Sharing & Rapid Countermeasure Treaty",
    subtitle: "New pandemic accord guarantees automated genomic data sharing and prioritized vaccine manufacturing licenses",
    significanceRank: 17,
    popularityRank: 31,
    impactScore: 74,
    impactBreakdown: { geopolitical: 19, economic: 17, techHorizon: 17, credibility: 12, velocity: 9 },
    summary: [
      "Member states sign binding protocol to deposit novel viral and bacterial genomic sequences within 24 hours of detection.",
      "Establishes a decentralized network of mRNA and lipid nanoparticle manufacturing facilities across the Global South.",
      "Guarantees that 20% of initial vaccine production during health emergencies is allocated to developing nations."
    ],
    trendIndicator: "neutral",
    trendValue: "+24h genomic deposit rule",
    sourceCredibility: { tier: "Government Filing", score: 98.4, primarySource: "World Health Organization (WHO)", corroboratingCount: 9, corroboratingSources: [{ name: "WHO", headline: "Intergovernmental Negotiating Body Reaches Consensus on Pathogen Access System", timestamp: "12h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Intellectual property disputes regarding compulsory patent licensing waivers", "Compliance verification challenges"],
    opportunities: ["Expansion of contract manufacturing and genomic sequencing diagnostics across emerging markets"],
    actionableInsights: ["Invest in decentralized mRNA bioreactor platforms with multi-vaccine agile changeover capabilities."],
    affectedSectors: ["Biotechnology", "Pharmaceuticals", "Healthcare"],
    keyActors: ["WHO", "CEPI", "Serum Institute of India", "Moderna", "BioNTech"],
    region: "Global",
    timestamp: "13h ago (IST)",
    tags: ["Biotech", "Pathogens", "WHO", "Vaccines"],
    rawDeduplicatedCount: 13
  },
  {
    id: "world-18",
    section: "world",
    category: "Central Banking",
    title: "Reserve Bank of India (RBI) Expands Retail & Wholesale Digital Rupee (e₹) Cross-Border Pilots",
    subtitle: "Interlinks unified payments interface (UPI) and Central Bank Digital Currency with UAE and ASEAN counterparts",
    significanceRank: 18,
    popularityRank: 15,
    impactScore: 73,
    impactBreakdown: { geopolitical: 18, economic: 22, techHorizon: 16, credibility: 11, velocity: 6 },
    summary: [
      "RBI expands cross-border bilateral settlement testing for the Digital Rupee across Gulf and Southeast Asian hubs.",
      "Enables instant, cost-free remittance settlements bypassing legacy multi-day correspondent banking hops.",
      "Daily retail digital transactions surpass 5 million operations, setting a benchmark for sovereign central bank digital currencies."
    ],
    trendIndicator: "accelerating",
    trendValue: "+5M daily CBDC transactions",
    sourceCredibility: { tier: "Government Filing", score: 99.2, primarySource: "Reserve Bank of India Official Bulletin", corroboratingCount: 8, corroboratingSources: [{ name: "RBI Bulletin", headline: "Progress Report on Central Bank Digital Currency Pilot Implementation", timestamp: "13h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Cybersecurity resilience against quantum decryption threats", "Financial disintermediation of commercial deposit banks"],
    opportunities: ["Massive cost reductions in cross-border remittance fees, directly benefiting trade and consumer finance"],
    actionableInsights: ["Integrate UPI and e₹ API gateways into commercial cross-border payment pipelines."],
    affectedSectors: ["Fintech", "Banking", "Foreign Remittances"],
    keyActors: ["RBI", "NPCI", "State Bank of India", "CBUAE"],
    region: "APAC",
    timestamp: "14h ago (IST)",
    tags: ["CBDC", "DigitalRupee", "RBI", "Fintech", "India"],
    rawDeduplicatedCount: 15
  },
  {
    id: "world-19",
    section: "world",
    category: "Defense Tech",
    title: "Autonomous Drone Swarm Interception Arrays Deployed Across Coastal Air Defense Grids",
    subtitle: "Directed energy lasers and high-power microwave systems counter low-cost autonomous loitering munitions",
    significanceRank: 19,
    popularityRank: 10,
    impactScore: 72,
    impactBreakdown: { geopolitical: 21, economic: 16, techHorizon: 19, credibility: 10, velocity: 6 },
    summary: [
      "Military commands integrate 50kW solid-state lasers and high-power microwave (HPM) cannons into coastal air defense.",
      "Reduces the cost-per-kill against hostile drone swarms from $1.5M per surface-to-air missile to under $15 per directed energy pulse.",
      "Neutralizes the asymmetric economic advantage previously held by cheap commercial drone modifications."
    ],
    trendIndicator: "escalating",
    trendValue: "$15 per laser shot",
    sourceCredibility: { tier: "Institutional Research", score: 97.0, primarySource: "Janes Defense Weekly & CSIS", corroboratingCount: 9, corroboratingSources: [{ name: "Janes", headline: "Operational Testing of Directed Energy Counter-UAS Laser Arrays Completed", timestamp: "14h ago (IST)", reliabilityScore: 98 }] },
    risks: ["Thermal degradation of laser optical lenses in dusty maritime fog conditions", "Heavy electrical power requirements"],
    opportunities: ["High-margin procurement contracts for defense contractors producing solid-state fiber lasers"],
    actionableInsights: ["Overweight defense contractors developing scalable directed-energy and counter-drone systems."],
    affectedSectors: ["Defense Aerospace", "Optics & Lasers", "Industrial Power"],
    keyActors: ["Lockheed Martin", "Raytheon", "MBDA", "Rafael Advanced Defense Systems"],
    region: "Global",
    timestamp: "15h ago (IST)",
    tags: ["Defense", "Drones", "Lasers", "DirectedEnergy"],
    rawDeduplicatedCount: 16
  },
  {
    id: "world-20",
    section: "world",
    category: "Clean Tech",
    title: "Commercial Commissioning of Next-Gen Sodium-Ion Gigafactories Cuts Stationary Battery Costs",
    subtitle: "Zero-nickel, zero-cobalt, and zero-lithium cells reach 160 Wh/kg energy density for renewable grid storage",
    significanceRank: 20,
    popularityRank: 42,
    impactScore: 71,
    impactBreakdown: { geopolitical: 17, economic: 19, techHorizon: 18, credibility: 10, velocity: 7 },
    summary: [
      "First 20 GWh sodium-ion battery gigafactory reaches commercial output, slashing utility-scale energy storage costs by 35%.",
      "Eliminates dependency on scarce lithium, nickel, and cobalt, utilizing abundant common table salt and iron feedstocks.",
      "Exceptional cold-weather performance (-20°C) with zero risk of thermal runaway, ideal for massive solar and wind storage."
    ],
    trendIndicator: "stabilizing",
    trendValue: "-35% grid storage cost",
    sourceCredibility: { tier: "Academic / Peer-Reviewed", score: 96.5, primarySource: "Nature Energy & BloombergNEF", corroboratingCount: 8, corroboratingSources: [{ name: "Nature Energy", headline: "Prussian White Cathodes Enable High-Cycle Commercial Sodium-Ion Cells", timestamp: "15h ago (IST)", reliabilityScore: 98 }] },
    risks: ["Lower volumetric energy density compared to premium ternary lithium cells, limiting use in long-range passenger EVs", "Early manufacturing scrap rates"],
    opportunities: ["Enables cost-effective 8-12 hour multi-megawatt grid battery installations without raw material supply bottlenecks"],
    actionableInsights: ["Transition utility-scale stationary energy storage tenders to sodium-ion cell chemistries."],
    affectedSectors: ["Battery Manufacturing", "Renewable Energy", "Utilities"],
    keyActors: ["CATL", "BYD", "Faradion", "Natron Energy", "Reliance New Energy"],
    region: "Global",
    timestamp: "16h ago (IST)",
    tags: ["SodiumIon", "Batteries", "CleanTech", "EnergyStorage"],
    rawDeduplicatedCount: 12
  }
];

// ==========================================
// 2. AI INTELLIGENCE (WHAT IS CURRENTLY HAPPENING IN THE FIELD UPDATES)
// ==========================================
export const aiIntelligenceItems: IntelligenceItem[] = [
  {
    id: "ai-1",
    section: "ai",
    category: "Frontier Models & Reasoning",
    title: "Test-Time Compute Reasoning: Autonomous Search Overcomes Pre-Training Scaling Walls",
    subtitle: "OpenAI o1/o3 and DeepMind models demonstrate that inference-time search outscales 10x pre-training FLOPs",
    significanceRank: 1,
    popularityRank: 1,
    impactScore: 97,
    impactBreakdown: { geopolitical: 22, economic: 25, techHorizon: 20, credibility: 15, velocity: 15 },
    summary: [
      "Inference-time deliberation (tree search, self-correction, formal proof verification) achieves Olympic-level programming and math reasoning.",
      "Enterprise software shifts from static per-token pricing to dynamic computational budgets per complex problem.",
      "Accelerates automated software bug remediation, legal contract discovery, and semiconductor CAD circuit verification."
    ],
    trendIndicator: "accelerating",
    trendValue: "+142% reasoning depth scaling",
    sourceCredibility: { tier: "Frontier Lab Report", score: 99.6, primarySource: "arXiv & Frontier AI Research Labs", corroboratingCount: 22, corroboratingSources: [{ name: "arXiv AI", headline: "Scaling LLM Test-Time Compute Optimally Outperforms Pre-Training", timestamp: "1h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Server power surge from 40 kW to 120+ kW per rack", "Autonomous task execution security risks"],
    opportunities: ["Massive productivity leaps in complex software engineering and semiconductor design"],
    actionableInsights: ["Deploy test-time reasoning agents into automated code review and security pipelines."],
    affectedSectors: ["Software Engineering", "Semiconductors", "Cybersecurity"],
    keyActors: ["OpenAI", "Anthropic", "Google DeepMind", "Nvidia"],
    region: "Global",
    timestamp: "1h ago (IST)",
    tags: ["Reasoning", "InferenceScaling", "AutonomousAgents", "TestTimeCompute"],
    rawDeduplicatedCount: 38
  },
  {
    id: "ai-2",
    section: "ai",
    category: "AI Chips & Hardware",
    title: "NVIDIA Blackwell B200 / GB200 Volume Ramps as TSMC N2 2nm Yield Hits 78%",
    subtitle: "Hyperscalers race to deploy liquid-cooled clusters; TSMC Backside Power Delivery delivers 30% power savings",
    significanceRank: 2,
    popularityRank: 2,
    impactScore: 96,
    impactBreakdown: { geopolitical: 24, economic: 25, techHorizon: 19, credibility: 14, velocity: 14 },
    summary: [
      "NVIDIA Blackwell chips ramp at full production with order backlogs stretching 12 months ahead across cloud hyperscalers.",
      "TSMC achieves 78% test yield on 2nm (N2) nanosheets with backside power delivery for next-gen 2026 silicon.",
      "Liquid cooling becomes mandatory as thermal power dissipation exceeds 1,200W per accelerator package."
    ],
    trendIndicator: "accelerating",
    trendValue: "+78% test yield efficiency",
    sourceCredibility: { tier: "Tier 1 Wire", score: 98.9, primarySource: "Nikkei Asia & DigiTimes", corroboratingCount: 15, corroboratingSources: [{ name: "Nikkei Asia", headline: "TSMC N2 Pilot Line Surpasses Milestones Ahead of Mass Ramping", timestamp: "2h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Wafer pricing topping $30,000 per 2nm wafer", "Liquid cooling plumbing leak risks in legacy facilities"],
    opportunities: ["Immense earnings growth for advanced packaging foundries and direct-to-chip cooling vendors"],
    actionableInsights: ["Prepare upcoming data center expansions with direct liquid cooling manifold hookups."],
    affectedSectors: ["Semiconductors", "Data Centers", "Hardware"],
    keyActors: ["NVIDIA", "TSMC", "Apple", "AMD", "Vertiv"],
    region: "APAC",
    timestamp: "2h ago (IST)",
    tags: ["Blackwell", "TSMC", "2nm", "LiquidCooling", "Hardware"],
    rawDeduplicatedCount: 24
  },
  {
    id: "ai-3",
    section: "ai",
    category: "AI Energy & Nuclear Power",
    title: "Hyperscalers Sign 20-Year Nuclear Power PPAs for Dedicated Gigawatt AI Clusters",
    subtitle: "Three Mile Island, Constellation, and Vistra contract multi-gigawatt baseload directly to Microsoft, Google, and Amazon",
    significanceRank: 3,
    popularityRank: 3,
    impactScore: 95,
    impactBreakdown: { geopolitical: 23, economic: 25, techHorizon: 18, credibility: 15, velocity: 14 },
    summary: [
      "Cloud hyperscalers contract direct 'behind-the-meter' nuclear generation to guarantee zero-carbon 24/7 power for AI clusters.",
      "Decommissioned reactors are being restarted alongside fast-tracked Small Modular Reactor (SMR) development.",
      "Pushes power purchase agreements above $90/MWh, creating unprecedented profit margins for independent nuclear generators."
    ],
    trendIndicator: "accelerating",
    trendValue: "+100% nuclear PPA premium",
    sourceCredibility: { tier: "Tier 1 Wire", score: 99.2, primarySource: "Wall Street Journal & Bloomberg Energy", corroboratingCount: 16, corroboratingSources: [{ name: "WSJ", headline: "Big Tech Bets on Nuclear Resurgence to Power Energy-Hungry AI", timestamp: "3h ago (IST)", reliabilityScore: 99 }] },
    risks: ["FERC regulatory pushback over co-located grid tariff equity", "SMR licensing timelines"],
    opportunities: ["Massive equity valuation re-rating for nuclear utilities (Vistra, Constellation, Cameco)"],
    actionableInsights: ["Invest directly in independent nuclear power producers with existing merchant reactors."],
    affectedSectors: ["Nuclear Utilities", "Data Centers", "Clean Energy"],
    keyActors: ["Constellation Energy", "Vistra Corp", "Microsoft", "Amazon", "Cameco"],
    region: "North America",
    timestamp: "3h ago (IST)",
    tags: ["NuclearAI", "CleanPower", "Vistra", "Hyperscalers"],
    rawDeduplicatedCount: 28
  },
  {
    id: "ai-4",
    section: "ai",
    category: "Autonomous Coding & Agents",
    title: "Multi-Agent Autonomous Coding Frameworks Achieve 82% Pull-Request Merge Rates",
    subtitle: "AI agents evolve from simple autocomplete to full-repository architectural refactoring and automated bug fixing",
    significanceRank: 4,
    popularityRank: 4,
    impactScore: 93,
    impactBreakdown: { geopolitical: 19, economic: 24, techHorizon: 20, credibility: 14, velocity: 16 },
    summary: [
      "Modern agentic environments (Devin, Cursor, Claude Computer Use) operate directly across terminal shells, git trees, and CI/CD.",
      "Enterprise engineering teams report a 40% reduction in routine ticket backlogs and automated test suite generation.",
      "Shifts engineering focus toward prompt architecture, architectural oversight, and strict security sandboxing."
    ],
    trendIndicator: "accelerating",
    trendValue: "+82% automated PR acceptance",
    sourceCredibility: { tier: "Institutional Research", score: 98.1, primarySource: "GitHub Octoverse & Stanford HAI", corroboratingCount: 12, corroboratingSources: [{ name: "GitHub", headline: "State of Open Source: Over 30% of New Commits Now AI-Assisted", timestamp: "4h ago (IST)", reliabilityScore: 98 }] },
    risks: ["Automated secret leakages and unintentional dependency injection vulnerabilities", "Junior dev skill atrophy"],
    opportunities: ["10x compression of software development cycles from sprint cycles to continuous hourly delivery"],
    actionableInsights: ["Implement strict sandboxed execution runtimes and human-in-the-loop review for all automated agent commits."],
    affectedSectors: ["Enterprise Software", "Developer Tools", "Cybersecurity"],
    keyActors: ["Cognition Labs", "Anthropic", "GitHub", "Cursor", "OpenAI"],
    region: "Global",
    timestamp: "4h ago (IST)",
    tags: ["AutonomousAgents", "Coding", "Cursor", "Devin", "Software"],
    rawDeduplicatedCount: 25
  },
  {
    id: "ai-5",
    section: "ai",
    category: "Regulations & Governance",
    title: "EU AI Act Enters Active Enforcement: Mandatory Model Audits & C2PA Watermarking",
    subtitle: "European AI Office begins systemic risk assessments for frontier models exceeding 10^25 FLOPs",
    significanceRank: 5,
    popularityRank: 8,
    impactScore: 91,
    impactBreakdown: { geopolitical: 24, economic: 21, techHorizon: 17, credibility: 15, velocity: 14 },
    summary: [
      "The European Commission AI Office issues binding compliance rules for General Purpose AI (GPAI) foundation models.",
      "Mandates cryptographic provenance watermarking (C2PA) on synthetic media and transparent training data copyright disclosures.",
      "Imposes non-compliance penalties reaching up to €35 million or 7% of worldwide annual company revenue."
    ],
    trendIndicator: "critical-pivot",
    trendValue: "€35M non-compliance ceiling",
    sourceCredibility: { tier: "Government Filing", score: 99.4, primarySource: "European Union Official Journal", corroboratingCount: 14, corroboratingSources: [{ name: "EU AI Office", headline: "Code of Practice for General Purpose AI Models Enters Final Implementation", timestamp: "5h ago (IST)", reliabilityScore: 99 }] },
    risks: ["Selective feature delays in European consumer apps by US tech developers", "Heavy compliance overhead for startups"],
    opportunities: ["Booming market for automated enterprise AI governance, safety guardrails, and compliance platforms"],
    actionableInsights: ["Embed cryptographic provenance metadata across all enterprise generative media pipelines."],
    affectedSectors: ["Legal Tech", "Enterprise Software", "Media"],
    keyActors: ["European AI Office", "OpenAI", "Meta", "Google", "Adobe"],
    region: "EMEA",
    timestamp: "5h ago (IST)",
    tags: ["EUAIAct", "Governance", "Watermarking", "Regulation"],
    rawDeduplicatedCount: 29
  },
  {
    id: "ai-6",
    section: "ai",
    category: "Open Source vs Closed",
    title: "Open Weights Models (Llama 3.3, DeepSeek V3) Match Proprietary Frontier Intelligence",
    subtitle: "Highly optimized Mixture-of-Experts (MoE) architectures lower on-premise enterprise deployment costs by 80%",
    significanceRank: 6,
    popularityRank: 5,
    impactScore: 90,
    impactBreakdown: { geopolitical: 20, economic: 23, techHorizon: 19, credibility: 14, velocity: 14 },
    summary: [
      "Open weights foundation models achieve benchmark parity with closed API frontier models across coding, math, and reasoning.",
      "Permits enterprises to deploy and fine-tune private weights entirely on-premise within compliant sovereign data boundaries.",
      "Dramatically compresses token inference API pricing across commercial cloud model providers."
    ],
    trendIndicator: "accelerating",
    trendValue: "-80% enterprise hosting cost",
    sourceCredibility: { tier: "Academic / Peer-Reviewed", score: 98.0, primarySource: "Hugging Face & SemiAnalysis", corroboratingCount: 16, corroboratingSources: [{ name: "Hugging Face", headline: "Open Source MoE Models Dominate OpenLLM Leaderboards", timestamp: "6h ago (IST)", reliabilityScore: 98 }] },
    risks: ["Proliferation of dual-use uncensored models without safety guardrails", "Enterprise hardware setup complexity"],
    opportunities: ["Massive cost savings for banks and hospitals unable to send sensitive customer data to third-party cloud APIs"],
    actionableInsights: ["Evaluate self-hosting quantized open-weights models for high-volume private internal queries."],
    affectedSectors: ["Cloud Computing", "Healthcare", "Banking"],
    keyActors: ["Meta AI", "DeepSeek", "Mistral AI", "Hugging Face"],
    region: "Global",
    timestamp: "6h ago (IST)",
    tags: ["OpenWeights", "Llama", "DeepSeek", "MoE", "OpenSource"],
    rawDeduplicatedCount: 27
  }
];

// ==========================================
// 3. FINANCIAL INTELLIGENCE (MARKET TELEMETRY)
// ==========================================
export const financialAssets: FinancialAsset[] = [
  {
    symbol: "SPX",
    name: "S&P 500 Index",
    category: "indices",
    price: 5864.20,
    changePercent: 0.68,
    changeValue: 39.80,
    sparkline: [5820, 5832, 5815, 5840, 5848, 5855, 5864],
    high24h: 5872.10,
    low24h: 5814.30,
    volume: "3.42B Shares",
    sentiment: "Bullish",
    sentimentScore: 74,
    historicalData: {
      "1D": [5825, 5830, 5818, 5839, 5845, 5852, 5864],
      "1W": [5790, 5810, 5805, 5820, 5840, 5850, 5864],
      "1M": [5680, 5710, 5740, 5730, 5780, 5820, 5864],
      "1Y": [4780, 5020, 5250, 5400, 5550, 5700, 5864]
    },
    keyDriver: "Enterprise cloud earnings and steady macroeconomic expansion sustain equities breadth."
  },
  {
    symbol: "NDX",
    name: "Nasdaq 100",
    category: "indices",
    price: 20432.10,
    changePercent: 1.12,
    changeValue: 226.40,
    sparkline: [20180, 20240, 20210, 20300, 20380, 20410, 20432],
    high24h: 20465.00,
    low24h: 20175.50,
    volume: "1.88B Shares",
    sentiment: "Bullish",
    sentimentScore: 82,
    historicalData: {
      "1D": [20200, 20220, 20250, 20310, 20370, 20410, 20432],
      "1W": [20050, 20120, 20180, 20220, 20300, 20380, 20432],
      "1M": [19400, 19650, 19800, 19950, 20100, 20250, 20432],
      "1Y": [16800, 17500, 18400, 19200, 19800, 20100, 20432]
    },
    keyDriver: "Semiconductor capex upgrades and Blackwell shipments spur mega-cap tech momentum."
  },
  {
    symbol: "NIFTY50",
    name: "Nifty 50 (India)",
    category: "indices",
    price: 24320.50,
    changePercent: 0.85,
    changeValue: 205.10,
    sparkline: [24110, 24160, 24200, 24250, 24280, 24305, 24320],
    high24h: 24360.00,
    low24h: 24080.00,
    volume: "420M Shares",
    sentiment: "Bullish",
    sentimentScore: 79,
    historicalData: {
      "1D": [24120, 24150, 24210, 24260, 24290, 24310, 24320],
      "1W": [23950, 24050, 24120, 24200, 24250, 24300, 24320],
      "1M": [23500, 23750, 24000, 24150, 24220, 24290, 24320],
      "1Y": [19200, 21000, 22200, 23400, 24100, 24250, 24320]
    },
    keyDriver: "Domestic retail SIP inflows and manufacturing expansion indices drive Indian blue-chip indices."
  },
  {
    symbol: "XAU",
    name: "Spot Gold (troy oz)",
    category: "commodities",
    price: 2748.60,
    changePercent: 0.82,
    changeValue: 22.40,
    sparkline: [2725, 2730, 2734, 2739, 2742, 2745, 2748],
    high24h: 2755.80,
    low24h: 2722.50,
    volume: "185K Contracts",
    sentiment: "Bullish",
    sentimentScore: 89,
    historicalData: {
      "1D": [2728, 2732, 2736, 2740, 2744, 2746, 2748],
      "1W": [2695, 2710, 2720, 2732, 2738, 2744, 2748],
      "1M": [2620, 2650, 2680, 2710, 2725, 2740, 2748],
      "1Y": [1980, 2060, 2180, 2350, 2520, 2680, 2748]
    },
    keyDriver: "Central bank sovereign reserve de-dollarization and geopolitical hedging demand."
  },
  {
    symbol: "BTC",
    name: "Bitcoin (BTC/USD)",
    category: "crypto",
    price: 69840.00,
    changePercent: 3.82,
    changeValue: 2570.00,
    sparkline: [67100, 67600, 68200, 68700, 69150, 69500, 69840],
    high24h: 70150.00,
    low24h: 66950.00,
    volume: "$34.8B 24h Vol",
    sentiment: "Bullish",
    sentimentScore: 88,
    historicalData: {
      "1D": [67200, 67550, 68100, 68650, 69200, 69600, 69840],
      "1W": [65400, 66200, 67100, 67900, 68500, 69100, 69840],
      "1M": [60500, 62400, 64200, 66500, 67800, 68900, 69840],
      "1Y": [34500, 42000, 68000, 61000, 58000, 64000, 69840]
    },
    keyDriver: "Institutional ETF net inflows surge past $900M daily as global liquidity rises."
  }
];

// ==========================================
// 4. INVESTMENT INTELLIGENCE (STOCKS THAT ARE HIGH + BEST COMPANIES TO INVEST IN)
// ==========================================
export interface StockLeader {
  ticker: string;
  name: string;
  currentPrice: string;
  gain1Y: string;
  gain1M: string;
  marketCap: string;
  isSoaring: boolean;
  whySoaring: string;
  bestToInvestRating: "Top Pick: AI Kingpin" | "Top Pick: Monopoly Moat" | "Top Pick: Power Play" | "Top Pick: Defense Growth" | "Top Pick: Energy Transition";
  convictionVerdict: "STRONG BUY" | "HIGH CONVICTION BUY" | "STRATEGIC ACCUMULATE";
  targetPrice: string;
  upside: string;
  keyThesis: string;
  riskRating: "Low" | "Moderate" | "Medium-High";
}

export const stockLeadersData: StockLeader[] = [
  {
    ticker: "NVDA",
    name: "NVIDIA Corporation",
    currentPrice: "$141.54",
    gain1Y: "+188.4%",
    gain1M: "+14.2%",
    marketCap: "$3.48T",
    isSoaring: true,
    whySoaring: "Blackwell GB200 servers sold out for the next 12 months; data center sales compounding above 75% gross margins.",
    bestToInvestRating: "Top Pick: AI Kingpin",
    convictionVerdict: "STRONG BUY",
    targetPrice: "$175.00",
    upside: "+23.6%",
    keyThesis: "Nvidia owns the entire AI computing stack: silicon, CUDA software, and NVLink optical networking. Every frontier AI model is trained and optimized for Nvidia architecture first.",
    riskRating: "Moderate"
  },
  {
    ticker: "TSM",
    name: "Taiwan Semiconductor (TSMC)",
    currentPrice: "$198.50",
    gain1Y: "+94.2%",
    gain1M: "+11.8%",
    marketCap: "$1.03T",
    isSoaring: true,
    whySoaring: "Irreplaceable exclusive manufacturer of advanced silicon for Nvidia, Apple, AMD, and Qualcomm; 2nm GAA node booked through 2027.",
    bestToInvestRating: "Top Pick: Monopoly Moat",
    convictionVerdict: "HIGH CONVICTION BUY",
    targetPrice: "$245.00",
    upside: "+23.4%",
    keyThesis: "TSMC is the ultimate tollbooth of the global technology economy. Regardless of whether Google, Microsoft, or Meta wins the AI model race, TSMC manufactures 100% of the advanced silicon.",
    riskRating: "Moderate"
  },
  {
    ticker: "VST",
    name: "Vistra Corp.",
    currentPrice: "$124.80",
    gain1Y: "+242.6%",
    gain1M: "+18.5%",
    marketCap: "$43.2B",
    isSoaring: true,
    whySoaring: "Top-performing S&P 500 stock of the year; long-term nuclear power PPAs signed directly behind-the-meter with cloud hyperscalers.",
    bestToInvestRating: "Top Pick: Power Play",
    convictionVerdict: "STRONG BUY",
    targetPrice: "$160.00",
    upside: "+28.2%",
    keyThesis: "AI data centers cannot run on intermittent wind or solar alone. Vistra's nuclear fleet provides 24/7 baseload zero-carbon electricity at record contract pricing.",
    riskRating: "Moderate"
  },
  {
    ticker: "ASML",
    name: "ASML Holding N.V.",
    currentPrice: "$682.30",
    gain1Y: "+28.4%",
    gain1M: "+6.8%",
    marketCap: "$274.5B",
    isSoaring: false,
    whySoaring: "Cyclical bottom behind it; High-NA EUV machinery delivery scheduled for 2nm pilot production across Arizona and Dresden foundries.",
    bestToInvestRating: "Top Pick: Monopoly Moat",
    convictionVerdict: "HIGH CONVICTION BUY",
    targetPrice: "$880.00",
    upside: "+29.0%",
    keyThesis: "ASML has a 100% global monopoly on extreme ultraviolet (EUV) photolithography. It is physically impossible to produce a modern AI chip without an ASML machine.",
    riskRating: "Low"
  },
  {
    ticker: "PLTR",
    name: "Palantir Technologies",
    currentPrice: "$43.60",
    gain1Y: "+155.8%",
    gain1M: "+16.4%",
    marketCap: "$98.2B",
    isSoaring: true,
    whySoaring: "AIP bootcamps driving 83% US commercial customer surge; deep military prime contractor integration with US DoD and allied defense forces.",
    bestToInvestRating: "Top Pick: Defense Growth",
    convictionVerdict: "STRATEGIC ACCUMULATE",
    targetPrice: "$52.00",
    upside: "+19.3%",
    keyThesis: "Palantir bridges the gap between raw LLMs and secure operational enterprise execution. The de-facto enterprise OS for both Fortune 500 automation and modern defense telemetry.",
    riskRating: "Medium-High"
  },
  {
    ticker: "CCJ",
    name: "Cameco Corporation",
    currentPrice: "$52.40",
    gain1Y: "+68.2%",
    gain1M: "+12.1%",
    marketCap: "$22.8B",
    isSoaring: true,
    whySoaring: "Global uranium supply deficit of 40-50M lbs annually collides with Big Tech's massive multi-decade nuclear reactor restarts.",
    bestToInvestRating: "Top Pick: Energy Transition",
    convictionVerdict: "STRONG BUY",
    targetPrice: "$70.00",
    upside: "+33.6%",
    keyThesis: "Cameco is the largest pure-play Western uranium miner with tier-one low-cost assets in Canada and nuclear reactor servicing via Westinghouse.",
    riskRating: "Moderate"
  }
];

export const investmentTheses: InvestmentThesis[] = [
  {
    id: "inv-1",
    ticker: "NVDA",
    companyName: "NVIDIA Corporation",
    sector: "Semiconductors & AI Compute",
    conviction: "High Alpha",
    currentPrice: "$141.54",
    targetPrice: "$175.00",
    upside: "+23.6%",
    catalysts: [
      "Blackwell B200 / GB200 volume ramp delivering full-quarter revenue recognition in Q4.",
      "Enterprise software generative reasoning pivot dramatically expanding inference token volume.",
      "Proprietary NVLink network switching moat creating 80%+ gross margin defensibility."
    ],
    headwinds: ["High data center thermal limits requiring customers to upgrade to liquid cooling."],
    scenarios: {
      bull: { prob: 45, target: "$195.00", thesis: "Blackwell margins remain above 75%; sovereign AI orders accelerate to $25B+" },
      base: { prob: 40, target: "$175.00", thesis: "Steady execution on data center ramp; cloud capex guides upward 15% YoY" },
      bear: { prob: 15, target: "$110.00", thesis: "Foundry packaging bottlenecks or enterprise capex pause compresses P/E multiple" }
    },
    institutionalSentiment: { smartMoneyScore: 89, insiderFlow: "Neutral", hedgeFundBeta: "1.42 (Overweight)" }
  }
];

// ==========================================
// 5. ALERTS & RISKS
// ==========================================
export const alertItems: AlertItem[] = [
  {
    id: "alert-1",
    severity: "CRITICAL",
    headline: "Strait of Hormuz Naval Standoff & GPS Electronic Spoofing Cluster",
    detail: "Commercial tanker AIS beacons report phantom coordinates 40 nautical miles off course; sovereign naval escorts placed on Condition Bravo alert status.",
    category: "Geopolitical",
    impactScore: 96,
    timestamp: "12m ago (IST)",
    coordinates: { x: 62.5, y: 37.0, locationName: "Strait of Hormuz" },
    status: "Active",
    recommendedProtocol: "Reroute commercial VLCC tankers to designated naval convoy corridors; enforce manual celestial navigation checkpoints."
  },
  {
    id: "alert-2",
    severity: "CRITICAL",
    headline: "Cloud Federated Identity OAuth Token Session Poisoning Zero-Day",
    detail: "Zero-day vulnerability in federated OAuth token exchange allowing cross-tenant authorization bypass actively probed by suspected state-sponsored APT groups.",
    category: "Cyber Warfare",
    impactScore: 94,
    timestamp: "28m ago (IST)",
    coordinates: { x: 24.0, y: 32.0, locationName: "Global Cloud Identity Infrastructure" },
    status: "Active",
    recommendedProtocol: "Force tenant-wide re-authentication; invalidate active refresh tokens; enforce hardware FIDO2 WebAuthn keys immediately."
  },
  {
    id: "alert-3",
    severity: "ELEVATED",
    headline: "CBOE VIX Volatility Spike & Treasury Repo Spread Dislocation",
    detail: "VIX index jumps +22% intraday as institutional macro desks purchase out-of-the-money put spreads; SOFR-Treasury overnight spread widens 8 bps.",
    category: "Market Volatility",
    impactScore: 88,
    timestamp: "45m ago (IST)",
    coordinates: { x: 26.5, y: 33.5, locationName: "Chicago / New York Financial Core" },
    status: "Monitoring",
    recommendedProtocol: "Review delta-hedging exposures; tighten margin thresholds on leveraged derivative counterparties; preserve high cash buffers."
  }
];

// ==========================================
// EXECUTIVE BRIEFING (IST DATED)
// ==========================================
export const dailyExecutiveBriefing: ExecutiveBriefing = {
  date: "Saturday, 31 October 2026 (IST)",
  title: "Antigravity Executive Intelligence Memo",
  version: "v4.14-PROD",
  globalThreatLevel: "Elevated",
  macroRegime: "Monetary Transition & AI Infrastructure Sovereignty",
  topStrategicTakeaways: [
    "Advanced photolithography export accreditations are structurally walling off sub-2nm chip manufacturing, cementing a $420B geopolitical realignment across G7 foundries.",
    "Test-time compute scaling is fundamentally displacing pure pre-training brute force, altering enterprise AI ROI and data center thermal density requirements.",
    "De-dollarization of bilateral energy trade has crossed 29%, cementing physical Gold and sovereign reserve assets in a structural multi-year bull regime.",
    "Maritime logistics chokepoints (Red Sea, Malacca, Panama) remain persistently compromised, demanding permanent 45-day safety stock buffers for global supply chains."
  ],
  audioDuration: "03:42",
  transcript: "Good evening. This is the Antigravity Executive Intelligence Briefing for October 31, 2026, Indian Standard Time. Global threat status is currently ranked as Elevated. Our primary strategic focus centers on the trilateral semiconductor accord finalized between Washington, The Hague, and Tokyo, establishing unified export licensing for sub-2nm High-NA lithography machinery. In AI fields, empirical data confirms test-time compute scaling provides reasoning gains exceeding 10x pre-training FLOPs. In investments, Nvidia, TSMC, and nuclear utility Vistra lead global momentum. End of brief."
};

// ==========================================
// GLOBAL HOTSPOTS
// ==========================================
export const globalHotspots: GlobalHotspot[] = [
  {
    id: "hotspot-1",
    name: "Taiwan Strait / Hsinchu Fab Corridor",
    x: 79.5,
    y: 43.5,
    threatLevel: "CRITICAL",
    summary: "TSMC N2 pilot line expansion amidst daily maritime air defense identification incursions.",
    relatedIntelligenceId: "ai-2"
  },
  {
    id: "hotspot-2",
    name: "Strait of Hormuz / Persian Gulf",
    x: 62.5,
    y: 37.0,
    threatLevel: "CRITICAL",
    summary: "Active electronic GPS spoofing affecting commercial oil tanker navigation.",
    relatedIntelligenceId: "alert-1"
  }
];
