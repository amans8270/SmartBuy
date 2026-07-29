"use client";

import { Modal } from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";
import { Keyboard, Zap } from "lucide-react";

interface HotkeyModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface HotkeyItem {
  keys: string[];
  description: string;
  scope: string;
}

export function HotkeyModal({ isOpen, onClose }: HotkeyModalProps) {
  const shortcuts: HotkeyItem[] = [
    { keys: ["⌘", "K"], description: "Open Universal Command Palette & Search", scope: "Global OS" },
    { keys: ["Shift", "S"], description: "Start / Stop System Engine Process", scope: "Global OS" },
    { keys: ["Shift", "?"], description: "Toggle Keyboard Shortcuts Cheat Sheet", scope: "Global OS" },
    { keys: ["A"], description: "Approve Trade Recommendation", scope: "Approval Center" },
    { keys: ["R"], description: "Reject Trade Recommendation", scope: "Approval Center" },
    { keys: ["P"], description: "Execute Trade in Paper Mode", scope: "Approval Center" },
    { keys: ["W"], description: "Add Opportunity to Watchlist", scope: "Approval Center" },
    { keys: ["Esc"], description: "Close Active Modal / Drawer", scope: "Global OS" },
  ];

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Keyboard Shortcuts Cheat Sheet">
      <div className="space-y-4 pt-1">
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <Keyboard className="h-5 w-5 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">SmartBuy OS Hotkey Directory</h3>
          </div>
          <Badge tone="profit">INSTANT KEYBOARD NAVIGATION</Badge>
        </div>

        <div className="grid gap-2.5">
          {shortcuts.map((sc) => (
            <div
              key={sc.description}
              className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-black/40 p-2.5 hover:bg-white/5 transition-colors"
            >
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1">
                  {sc.keys.map((k) => (
                    <kbd
                      key={k}
                      className="rounded border border-white/20 bg-white/10 px-2 py-0.5 font-mono text-xs text-cyan-300 font-bold shadow-sm"
                    >
                      {k}
                    </kbd>
                  ))}
                </div>
                <span className="text-xs font-semibold text-white/90">{sc.description}</span>
              </div>
              <Badge tone="default" className="text-[10px]">
                {sc.scope}
              </Badge>
            </div>
          ))}
        </div>

        <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/5 p-3 flex items-center gap-2.5">
          <Zap className="h-4 w-4 text-cyan-400 shrink-0" />
          <p className="text-[11px] text-[var(--muted)] font-mono">
            Tip: Press <kbd className="text-cyan-300 font-bold">Shift + ?</kbd> anywhere in the application to toggle this cheat sheet modal.
          </p>
        </div>
      </div>
    </Modal>
  );
}
