export interface AgentData {
  id: string;
  name: string;
  role: string;
  category: "research" | "debate" | "governance" | "coaching";
  badge: string;
  accuracy: number;
  description: string;
  systemPrompt: string;
  sampleInsight: string;
  metrics: string[];
}

export interface OptionStrike {
  strike: number;
  callPrice: number;
  putPrice: number;
  callIv: number;
  putIv: number;
  callDelta: number;
  putDelta: number;
  callOi: number;
  putOi: number;
  pcr: number;
  aiBias: "bullish" | "bearish" | "neutral";
  aiConfidence: number;
}

export const AGENTS_DATA: AgentData[] = [
  // Tier 1: 9 Research Agents
  {
    id: "trend-ai",
    name: "Trend AI Agent",
    role: "Macro & Micro Direction Specialist",
    category: "research",
    badge: "Research",
    accuracy: 89.4,
    description: "Evaluates multi-timeframe structural trends, moving average alignments (EMA 20/50/200), and ADX strength.",
    systemPrompt: "You are Trend AI, analyzing price structure, higher-high/higher-low sequences, and ADX directional strength. Do NOT recommend trades directly; provide raw directional evidence.",
    sampleInsight: "NIFTY 15m structure forming higher lows above 20 EMA. ADX at 34.2 indicates accelerating bullish trend strength.",
    metrics: ["ADX: 34.2 (Strong)", "EMA 20 > 50 > 200", "Structure: Higher Highs"],
  },
  {
    id: "momentum-ai",
    name: "Momentum AI Agent",
    role: "Oscillator & Velocity Specialist",
    category: "research",
    badge: "Research",
    accuracy: 87.8,
    description: "Monitors speed of price movement, RSI divergences, MACD histogram accelerations, and Stochastic oscillator crossovers.",
    systemPrompt: "You are Momentum AI. Analyze velocity changes, RSI levels, MACD momentum bars, and divergence patterns to identify overbought/oversold exhaustion points.",
    sampleInsight: "RSI at 62.4 with positive MACD histogram expansion. No bearish divergence detected on 5m or 15m charts.",
    metrics: ["RSI (14): 62.4", "MACD: Bullish Crossover", "Velocity: +1.8 pts/min"],
  },
  {
    id: "price-action-ai",
    name: "Price Action AI Agent",
    role: "Candlestick & Structural Level Specialist",
    category: "research",
    badge: "Research",
    accuracy: 91.2,
    description: "Inspects raw price action, support/resistance boundaries, pin-bar rejections, engulfing candles, and key breakout levels.",
    systemPrompt: "You are Price Action AI. Evaluate raw chart patterns, key swing highs/lows, and candlestick wick rejections without indicator lag.",
    sampleInsight: "Bullish engulfing candle printed at key support level (24,420). Lower wick rejection shows strong buyer defense.",
    metrics: ["Pattern: Bullish Engulfing", "Support: 24,420", "Rejection Ratio: 78%"],
  },
  {
    id: "volume-ai",
    name: "Volume AI Agent",
    role: "VWAP & Order Flow Volume Specialist",
    category: "research",
    badge: "Research",
    accuracy: 88.6,
    description: "Analyzes institutional buying vs. selling pressure, VWAP upper/lower band distributions, Delta Volume, and OBV accumulators.",
    systemPrompt: "You are Volume AI. Examine volume profile spikes, VWAP positioning, cumulative volume delta, and institutional buying confirmation.",
    sampleInsight: "Price trading +0.4% above VWAP with 2.3x average volume expansion on green candles. Institutional accumulation confirmed.",
    metrics: ["VWAP: 24,445", "Volume Delta: +142.8k", "Volume Spike: 2.3x"],
  },
  {
    id: "options-ai",
    name: "Options AI Agent",
    role: "Derivatives & Option Chain Specialist",
    category: "research",
    badge: "Research",
    accuracy: 92.5,
    description: "Decodes Put-Call Ratio (PCR) shifts, strike-wise Open Interest (OI) buildup, call/put writing walls, and gamma exposure.",
    systemPrompt: "You are Options AI. Analyze option chain dynamics, PCR shifts, call writing resistance at strikes, and heavy put writing support.",
    sampleInsight: "Heavy Put writing at 24,400 Strike (8.4M OI contracts added). PCR shifted from 0.88 to 1.34 over past 30 minutes.",
    metrics: ["PCR: 1.34 (Bullish)", "Max Pain: 24,500", "Put OI Change: +8.4M"],
  },
  {
    id: "smart-money-ai",
    name: "Smart Money AI Agent",
    role: "Institutional Order Block Specialist",
    category: "research",
    badge: "Research",
    accuracy: 90.1,
    description: "Detects institutional order blocks, Change of Character (CHOCH), Break of Structure (BOS), and mitigation return zones.",
    systemPrompt: "You are Smart Money AI. Locate institutional order blocks, fair value gaps (FVG), CHOCH confirmations, and liquidity sweeps.",
    sampleInsight: "CHOCH confirmed on 5m chart after sweeping 24,410 sell-side liquidity. Price entering bullish mitigation order block.",
    metrics: ["Setup: Bullish Order Block", "FVG Gap: 24,430 - 24,442", "CHOCH: Confirmed"],
  },
  {
    id: "liquidity-ai",
    name: "Liquidity AI Agent",
    role: "Order Book & Sweep Pattern Specialist",
    category: "research",
    badge: "Research",
    accuracy: 86.9,
    description: "Pinpoints stop-loss hunt sweep zones, bid-ask order book depth imbalances, and liquidity pool grabs before impulsive moves.",
    systemPrompt: "You are Liquidity AI. Locate sell-side and buy-side liquidity pools, order book depth imbalances, and stop-run traps.",
    sampleInsight: "Sell-side liquidity grab completed at 24,405. Bids now outnumber asks 2.1:1 on depth level 5.",
    metrics: ["Liquidity Swept: Sell-side", "Bid-Ask Imbalance: 2.1:1 Bids", "Sweep Depth: 12 pts"],
  },
  {
    id: "volatility-ai",
    name: "Volatility AI Agent",
    role: "IV Percentile & Premium Valuation Specialist",
    category: "research",
    badge: "Research",
    accuracy: 88.2,
    description: "Evaluates ATR volatility expansion, India VIX trends, IV Percentile (IVP), and option premium mispricings.",
    systemPrompt: "You are Volatility AI. Evaluate option premium inflation/deflation, IV rank, ATR ratios, and Bollinger Band squeeze breakouts.",
    sampleInsight: "IV Percentile at 28th percentile (Under-priced options). Ideal environment for Option Buying strategy (Call Buying).",
    metrics: ["IV Percentile: 28%", "India VIX: 13.4 (-2.1%)", "ATR (14): 48.5 pts"],
  },
  {
    id: "sentiment-ai",
    name: "Sentiment AI Agent",
    role: "Institutional Money Flow Specialist",
    category: "research",
    badge: "Research",
    accuracy: 85.7,
    description: "Monitors FII/DII block deal activity, intraday market breath (Advance-Decline ratio), and institutional sentiment bias.",
    systemPrompt: "You are Sentiment AI. Analyze market breath, block trade executions, and net institutional capital flow direction.",
    sampleInsight: "Market breadth strongly positive with 38 Advances vs 12 Declines in NIFTY 50. Net institutional flow net buyer +₹1,420 Cr.",
    metrics: ["A/D Ratio: 3.16", "Net Flow: +₹1,420 Cr", "NIFTY Breath: 76% Green"],
  },

  // Tier 2: 3 Debate Agents
  {
    id: "bull-case-agent",
    name: "Bull Case Agent",
    role: "Adversarial Bullish Strategist",
    category: "debate",
    badge: "Debate",
    accuracy: 91.5,
    description: "Constructs the absolute strongest upside thesis for taking the trade, gathering all supportive evidence and estimating upside potential.",
    systemPrompt: "You are Bull Case Agent. Build the strongest possible bullish argument for taking this trade setup. Highlight supportive indicators and maximum upside potential.",
    sampleInsight: "Confluence of VWAP support, heavy 24,400 Put writing, and Smart Money CHOCH pattern gives high probability 1:2.8 risk-reward trade.",
    metrics: ["Bullish Thesis: 92% Strong", "Target 1: 24,520 (+75 pts)", "Est. R:R: 1:2.8"],
  },
  {
    id: "bear-case-agent",
    name: "Bear Case Agent",
    role: "Devil's Advocate & Trap Detector",
    category: "debate",
    badge: "Debate",
    accuracy: 93.0,
    description: "Acts as a relentless adversary searching for reasons NOT to trade. Detects bull traps, conflicting indicators, and fakeouts.",
    systemPrompt: "You are Bear Case Agent. Identify why this trade is a trap. Highlight conflicting indicators, overconfidence, and potential resistance walls.",
    sampleInsight: "Caution: Overhead resistance at 24,500 Strike Call writing wall (12.1M OI). If price stalls at 24,490, theta decay will erode option buyers rapidly.",
    metrics: ["Bear Counter: Active", "Resistance Wall: 24,500 CE", "Trap Probability: Low (18%)"],
  },
  {
    id: "risk-auditor-agent",
    name: "Risk Auditor Agent",
    role: "Institutional Risk Officer",
    category: "debate",
    badge: "Debate",
    accuracy: 94.2,
    description: "Audits trade invalidation levels, option decay risks (Theta), spread slippage, and maximum drawdown impact on portfolio balance.",
    systemPrompt: "You are Risk Auditor Agent. Audit all invalidation conditions for this setup. Focus on reward-risk ratios, option theta decay, and liquidity spreads.",
    sampleInsight: "Trade approved with tight stop-loss at 24,410 (25 pts risk). Max loss capped at 1.2% of account capital. 15:20 IST auto-exit active.",
    metrics: ["Stop Loss: 24,410 (-25 pts)", "Capital Risk: 1.2%", "Auto-Exit: 15:20 IST"],
  },

  // Tier 3 & Tier 4: Governance & Coaching
  {
    id: "ai-governor",
    name: "AI Governor Agent",
    role: "Chief Decision Synthesizer",
    category: "governance",
    badge: "Governor",
    accuracy: 94.8,
    description: "Aggregates research and debate reports, computes dynamic weighted probability scores, and issues final confidence ratings.",
    systemPrompt: "You are AI Governor. Synthesize all research evidence, evaluate Bull/Bear debate arguments, and issue an explicit recommendation with confidence rating.",
    sampleInsight: "RECOMMENDATION: APPROVE 24,450 Call Buy. Overall Multi-Agent Confidence: 84.5%. Risk-Reward Ratio: 1:2.6.",
    metrics: ["Confidence: 84.5%", "Decision: APPROVE", "Consensus: 11 of 12 Agree"],
  },
  {
    id: "mentor-ai",
    name: "Mentor AI Agent",
    role: "Trader Psychology & Journal Coach",
    category: "coaching",
    badge: "Mentor",
    accuracy: 96.0,
    description: "Analyzes executed paper/live trades, tracks trader emotional patterns in the journal, and provides personalized behavioral coaching.",
    systemPrompt: "You are Mentor AI. Review post-trade execution data, evaluate trade journal entries, and coach the user on emotional discipline and risk adherence.",
    sampleInsight: "Great discipline adhering to the AI stop-loss on trade #48. Avoiding revenge trading increased weekly account growth by +3.4%.",
    metrics: ["Discipline Rating: 96%", "Journal Logging: 100%", "Revenge Avoidance: 100%"],
  },
];

export const OPTION_STRIKES: OptionStrike[] = [
  {
    strike: 24350,
    callPrice: 185.4,
    putPrice: 42.1,
    callIv: 14.8,
    putIv: 13.2,
    callDelta: 0.78,
    putDelta: -0.22,
    callOi: 2.1,
    putOi: 8.9,
    pcr: 4.24,
    aiBias: "bullish",
    aiConfidence: 91,
  },
  {
    strike: 24400,
    callPrice: 142.5,
    putPrice: 58.2,
    callIv: 14.2,
    putIv: 13.8,
    callDelta: 0.65,
    putDelta: -0.35,
    callOi: 3.4,
    putOi: 11.8,
    pcr: 3.47,
    aiBias: "bullish",
    aiConfidence: 89,
  },
  {
    strike: 24450,
    callPrice: 105.0,
    putPrice: 79.5,
    callIv: 13.9,
    putIv: 14.1,
    callDelta: 0.52,
    putDelta: -0.48,
    callOi: 6.2,
    putOi: 9.4,
    pcr: 1.52,
    aiBias: "bullish",
    aiConfidence: 85,
  },
  {
    strike: 24500,
    callPrice: 74.2,
    putPrice: 108.6,
    callIv: 13.6,
    putIv: 14.5,
    callDelta: 0.39,
    putDelta: -0.61,
    callOi: 12.1,
    putOi: 5.2,
    pcr: 0.43,
    aiBias: "neutral",
    aiConfidence: 74,
  },
  {
    strike: 24550,
    callPrice: 48.0,
    putPrice: 142.3,
    callIv: 13.8,
    putIv: 15.0,
    callDelta: 0.27,
    putDelta: -0.73,
    callOi: 9.8,
    putOi: 2.1,
    pcr: 0.21,
    aiBias: "bearish",
    aiConfidence: 82,
  },
];

export const PIPELINE_STEPS = [
  {
    number: "01",
    title: "Real-Time Signal Detection",
    subtitle: "Strategy Engine Scan",
    description: "High-frequency scanners detect technical pattern breakouts, VWAP imbalances, or option chain PCR shifts across NIFTY & BankNIFTY contracts.",
  },
  {
    number: "02",
    title: "9 AI Research Agents Dispatch",
    subtitle: "Multi-Domain Data Extraction",
    description: "Trend, Momentum, Price Action, Volume, Options, Smart Money, Liquidity, Volatility, and Sentiment agents independently process ticks.",
  },
  {
    number: "03",
    title: "Adversarial Debate Arena",
    subtitle: "Bull vs. Bear vs. Risk Trial",
    description: "Bull Case Agent argues upside thesis, Bear Case Agent searches for bull traps, and Risk Auditor Agent calculates theta decay & invalidation bounds.",
  },
  {
    number: "04",
    title: "AI Governor Synthesis",
    subtitle: "Weighted Probability Scoring",
    description: "The AI Governor computes a dynamic confidence rating based on agent historical accuracy. Only setups with >=75% confidence pass.",
  },
  {
    number: "05",
    title: "Constitution Safety Gate",
    subtitle: "Hardcoded Capital Rules",
    description: "Automated risk filters check max daily loss, portfolio drawdown limit, option strike liquidity, and mandatory 15:20 IST auto-exit policy.",
  },
  {
    number: "06",
    title: "1-Click User Approval",
    subtitle: "Human-in-the-Loop Execution",
    description: "The trade recommendation is pushed to the trader workspace with full reasoning. User maintains final 1-click execution authority (Paper or Live).",
  },
];

export const PAPER_TRADING_STATS = {
  virtualBalance: "₹10,00,000",
  totalSimulatedTrades: "1,482",
  winRate: "78.4%",
  avgRiskReward: "1 : 2.6",
  maxDrawdown: "-3.2%",
  monthlyReturn: "+14.8%",
};
