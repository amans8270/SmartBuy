"use client";

import React, { useEffect, useState, useMemo, useCallback } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  Bot,
  Brain,
  CheckSquare,
  Clock,
  Compass,
  Cpu,
  Database,
  Flame,
  Globe,
  Layers,
  LineChart,
  Lock,
  Play,
  Radio,
  Search,
  Settings,
  Shield,
  Sliders,
  Sparkles,
  Square,
  TrendingUp,
  Zap,
} from "lucide-react";

import { useEngineStore } from "@/stores/engine-store";
import { useUiStore } from "@/stores/ui-store";
import { toast } from "sonner";

interface CommandItem {
  id: string;
  title: string;
  category: "Navigation" | "Engine Controls" | "Trading Modes";
  icon: React.ReactNode;
  shortcut?: string;
  action: () => void;
}

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
}

export function CommandPalette({ isOpen, onClose }: CommandPaletteProps) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);

  const isStarted = useEngineStore((s) => s.isStarted);
  const startEngine = useEngineStore((s) => s.start);
  const stopEngine = useEngineStore((s) => s.stop);

  const tradingMode = useUiStore((s) => s.tradingMode);
  const setTradingMode = useUiStore((s) => s.setTradingMode);

  const navigate = useCallback(
    (path: string) => {
      onClose();
      router.push(path);
    },
    [router, onClose],
  );

  const commands: CommandItem[] = useMemo(
    () => [
      // Navigation
      {
        id: "nav-dashboard",
        title: "Command Center Dashboard",
        category: "Navigation",
        icon: <Activity className="h-4 w-4 text-cyan-400" />,
        shortcut: "G D",
        action: () => navigate("/dashboard"),
      },
      {
        id: "nav-approval",
        title: "Approval Center (Pending Trades)",
        category: "Navigation",
        icon: <CheckSquare className="h-4 w-4 text-amber-400" />,
        shortcut: "G A",
        action: () => navigate("/approval"),
      },
      {
        id: "nav-positions",
        title: "Active Positions & Live PnL",
        category: "Navigation",
        icon: <Flame className="h-4 w-4 text-emerald-400" />,
        shortcut: "G P",
        action: () => navigate("/positions"),
      },
      {
        id: "nav-opportunities",
        title: "Trade Opportunity Scanner",
        category: "Navigation",
        icon: <Compass className="h-4 w-4 text-purple-400" />,
        action: () => navigate("/opportunities"),
      },
      {
        id: "nav-market",
        title: "Market Matrix & Option Chain",
        category: "Navigation",
        icon: <LineChart className="h-4 w-4 text-blue-400" />,
        shortcut: "G M",
        action: () => navigate("/market"),
      },
      {
        id: "nav-research",
        title: "Multi-Agent Research Hub",
        category: "Navigation",
        icon: <Brain className="h-4 w-4 text-pink-400" />,
        action: () => navigate("/research"),
      },
      {
        id: "nav-debate",
        title: "Bull vs Bear Debate Arena",
        category: "Navigation",
        icon: <Sparkles className="h-4 w-4 text-amber-300" />,
        action: () => navigate("/debate"),
      },
      {
        id: "nav-decision",
        title: "AI Decision Governor & Workflow",
        category: "Navigation",
        icon: <Cpu className="h-4 w-4 text-emerald-300" />,
        action: () => navigate("/decision"),
      },
      {
        id: "nav-risk",
        title: "Risk Department & Daily Limits",
        category: "Navigation",
        icon: <Shield className="h-4 w-4 text-rose-400" />,
        action: () => navigate("/risk"),
      },
      {
        id: "nav-broker",
        title: "Upstox Broker Portal",
        category: "Navigation",
        icon: <Globe className="h-4 w-4 text-blue-300" />,
        action: () => navigate("/broker"),
      },
      {
        id: "nav-paper",
        title: "Paper Trading Account",
        category: "Navigation",
        icon: <Layers className="h-4 w-4 text-indigo-400" />,
        action: () => navigate("/paper"),
      },
      {
        id: "nav-replay",
        title: "Historical Tick Replay Engine",
        category: "Navigation",
        icon: <Clock className="h-4 w-4 text-teal-400" />,
        action: () => navigate("/replay"),
      },
      {
        id: "nav-mentor",
        title: "Mentor AI Assistant",
        category: "Navigation",
        icon: <Bot className="h-4 w-4 text-fuchsia-400" />,
        action: () => navigate("/mentor"),
      },
      {
        id: "nav-settings",
        title: "System Settings",
        category: "Navigation",
        icon: <Settings className="h-4 w-4 text-gray-400" />,
        shortcut: "G S",
        action: () => navigate("/settings"),
      },

      // Engine Controls
      {
        id: "engine-start",
        title: "Start Trading OS Engine",
        category: "Engine Controls",
        icon: <Play className="h-4 w-4 text-emerald-400" />,
        shortcut: "Shift+S",
        action: () => {
          onClose();
          startEngine().then((ok) => {
            if (ok) toast.success("Trading Engine Started");
          });
        },
      },
      {
        id: "engine-stop",
        title: "Stop Trading OS Engine",
        category: "Engine Controls",
        icon: <Square className="h-4 w-4 text-rose-400" />,
        shortcut: "Shift+X",
        action: () => {
          onClose();
          stopEngine().then((ok) => {
            if (ok) toast.message("Trading Engine Paused");
          });
        },
      },

      // Trading Modes
      {
        id: "mode-paper",
        title: "Switch to PAPER Trading Mode",
        category: "Trading Modes",
        icon: <Zap className="h-4 w-4 text-indigo-400" />,
        action: () => {
          onClose();
          setTradingMode("PAPER");
          toast.info("Switched to PAPER Trading Mode");
        },
      },
      {
        id: "mode-live",
        title: "Switch to LIVE Trading Mode",
        category: "Trading Modes",
        icon: <AlertTriangle className="h-4 w-4 text-amber-500" />,
        action: () => {
          onClose();
          setTradingMode("LIVE");
          toast.warning("Switched to LIVE Trading Mode — Handle with caution!");
        },
      },
    ],
    [navigate, onClose, startEngine, stopEngine, setTradingMode],
  );

  const filteredCommands = useMemo(() => {
    if (!query.trim()) return commands;
    const q = query.toLowerCase();
    return commands.filter(
      (c) => c.title.toLowerCase().includes(q) || c.category.toLowerCase().includes(q),
    );
  }, [query, commands]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (!isOpen) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        setSelectedIndex((prev) => (prev + 1) % Math.max(1, filteredCommands.length));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setSelectedIndex((prev) =>
          prev === 0 ? Math.max(0, filteredCommands.length - 1) : prev - 1,
        );
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (filteredCommands[selectedIndex]) {
          filteredCommands[selectedIndex].action();
        }
      } else if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      }
    },
    [isOpen, filteredCommands, selectedIndex, onClose],
  );

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 px-4 bg-black/70 backdrop-blur-md">
        <motion.div
          initial={{ opacity: 0, scale: 0.96, y: -10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.96, y: -10 }}
          transition={{ duration: 0.15 }}
          className="w-full max-w-xl overflow-hidden rounded-xl border border-[var(--border)] bg-[#0d131d]/95 shadow-2xl shadow-cyan-950/40"
        >
          {/* Search Header */}
          <div className="flex items-center gap-3 border-b border-[var(--border)] px-4 py-3 bg-white/5">
            <Search className="h-4 w-4 text-[var(--accent)]" />
            <input
              type="text"
              autoFocus
              placeholder="Search commands, modules, or actions... (Esc to cancel)"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full bg-transparent text-sm text-white placeholder-[var(--muted)] outline-none"
            />
            <kbd className="rounded border border-white/20 bg-white/10 px-1.5 py-0.5 font-mono text-[10px] text-[var(--muted)]">
              ESC
            </kbd>
          </div>

          {/* Results List */}
          <div className="max-h-80 overflow-y-auto p-2">
            {filteredCommands.length === 0 ? (
              <div className="p-8 text-center text-xs text-[var(--muted)]">
                No matching commands found for &quot;{query}&quot;
              </div>
            ) : (
              filteredCommands.map((cmd, idx) => {
                const isSelected = idx === selectedIndex;
                return (
                  <button
                    key={cmd.id}
                    onClick={cmd.action}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs transition-colors cursor-pointer ${
                      isSelected
                        ? "bg-[var(--accent)]/15 text-white border border-[var(--accent)]/30"
                        : "text-white/80 hover:bg-white/5 border border-transparent"
                    }`}
                  >
                    <div className="flex items-center gap-2.5">
                      {cmd.icon}
                      <span className="font-medium">{cmd.title}</span>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-[10px] text-[var(--muted)]">{cmd.category}</span>
                      {cmd.shortcut && (
                        <kbd className="rounded border border-white/10 bg-black/40 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                          {cmd.shortcut}
                        </kbd>
                      )}
                    </div>
                  </button>
                );
              })
            )}
          </div>

          {/* Footer Info */}
          <div className="flex items-center justify-between border-t border-[var(--border)] px-4 py-2 text-[10px] text-[var(--muted)] bg-black/40">
            <div className="flex items-center gap-3">
              <span>↑↓ Navigate</span>
              <span>↵ Select</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span>Engine Status:</span>
              <span className={isStarted ? "text-emerald-400 font-semibold" : "text-rose-400 font-semibold"}>
                {isStarted ? "RUNNING" : "STOPPED"}
              </span>
              <span>· Mode:</span>
              <span className={tradingMode === "LIVE" ? "text-amber-400 font-semibold" : "text-cyan-400 font-semibold"}>
                {tradingMode}
              </span>
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
