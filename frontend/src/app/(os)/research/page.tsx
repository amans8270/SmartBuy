"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function ResearchPage() {
  return (
    <SimpleModulePage
      title="Research Department"
      subtitle="Multi-agent research evidence"
      queryKey={["research", "agents"]}
      path="/research/agents/stats"
      emptyTitle="No research session selected"
      emptyDescription="Open a report via opportunity_id when a session is active. Agent stats load when the API is available."
    />
  );
}
