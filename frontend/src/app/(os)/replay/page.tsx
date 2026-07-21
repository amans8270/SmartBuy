"use client";

import { ModulePage, EmptyState } from "@/components/trading/module-page";

export default function ReplayPage() {
  return (
    <ModulePage title="Replay" subtitle="Historical session playback">
      <EmptyState
        title="Load a replay session"
        description="Use the API to POST /replay/load, then stream ticks via WebSocket. UI controls ship in the next polish pass."
      />
    </ModulePage>
  );
}
