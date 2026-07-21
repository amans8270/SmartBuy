"use client";

import { ModulePage, EmptyState } from "@/components/trading/module-page";

export default function DebatePage() {
  return (
    <ModulePage
      title="Debate Engine"
      subtitle="Bull / Bear / Risk adversarial gate"
    >
      <EmptyState
        title="Awaiting debate report"
        description="When research completes, the debate engine publishes a report. Link from an opportunity or approval card to inspect consensus strength."
      />
    </ModulePage>
  );
}
