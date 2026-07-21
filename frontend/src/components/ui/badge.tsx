import { cn } from "@/lib/utils";

export function Badge({
  className,
  children,
  tone = "default",
}: {
  className?: string;
  children: React.ReactNode;
  tone?: "default" | "profit" | "loss" | "warn" | "paper" | "live";
}) {
  const tones: Record<string, string> = {
    default: "border-[var(--border)] text-[var(--muted)] bg-white/5",
    profit: "border-[var(--profit)]/40 text-[var(--profit)] bg-[var(--profit)]/10",
    loss: "border-[var(--loss)]/40 text-[var(--loss)] bg-[var(--loss)]/10",
    warn: "border-[var(--warn)]/40 text-[var(--warn)] bg-[var(--warn)]/10",
    paper: "border-emerald-400/40 text-emerald-300 bg-emerald-500/10",
    live: "border-rose-400/50 text-rose-300 bg-rose-500/15 animate-pulse",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
