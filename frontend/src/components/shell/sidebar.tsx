"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  Brain,
  Briefcase,
  Gauge,
  LayoutDashboard,
  LineChart,
  MessageSquare,
  Radio,
  Scale,
  Settings,
  Shield,
  Sparkles,
  Target,
  Wallet,
  Workflow,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useUiStore } from "@/stores/ui-store";

const NAV = [
  { href: "/dashboard", label: "Command", icon: LayoutDashboard },
  { href: "/approval", label: "Approval", icon: Shield, highlight: true },
  { href: "/positions", label: "Positions", icon: Briefcase },
  { href: "/market", label: "Market", icon: LineChart },
  { href: "/indicators", label: "Indicators", icon: Activity },
  { href: "/regime", label: "Regime", icon: Gauge },
  { href: "/strategies", label: "Strategies", icon: Target },
  { href: "/opportunities", label: "Opportunities", icon: Sparkles },
  { href: "/research", label: "Research", icon: Brain },
  { href: "/debate", label: "Debate", icon: MessageSquare },
  { href: "/decision", label: "Decision", icon: Scale },
  { href: "/risk", label: "Risk", icon: Shield },
  { href: "/execution", label: "Execution", icon: Radio },
  { href: "/paper", label: "Paper", icon: Wallet },
  { href: "/journal", label: "Journal", icon: BookOpen },
  { href: "/replay", label: "Replay", icon: Workflow },
  { href: "/mentor", label: "Mentor AI", icon: Bot },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const collapsed = useUiStore((s) => s.sidebarCollapsed);

  return (
    <aside
      className={cn(
        "flex h-full flex-col border-r border-[var(--border)] bg-[var(--panel)]/90 backdrop-blur-xl transition-all",
        collapsed ? "w-[72px]" : "w-56",
      )}
    >
      <div className="flex h-14 items-center gap-2 border-b border-[var(--border)] px-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-300">
          <Sparkles className="h-4 w-4" />
        </div>
        {!collapsed && (
          <div>
            <p className="text-sm font-semibold tracking-wide">SmartBuy</p>
            <p className="text-[10px] uppercase tracking-widest text-[var(--muted)]">
              Trading OS
            </p>
          </div>
        )}
      </div>
      <nav className="flex-1 space-y-0.5 overflow-y-auto p-2">
        {NAV.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-cyan-500/15 text-cyan-200"
                  : "text-[var(--muted)] hover:bg-white/5 hover:text-white",
                item.highlight && !active && "text-amber-200/90",
              )}
              title={item.label}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
