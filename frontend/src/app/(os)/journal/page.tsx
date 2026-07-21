"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function JournalPage() {
  return (
    <SimpleModulePage
      title="Trade Journal"
      subtitle="Post-trade notes and review entries"
      queryKey={["journal"]}
      path="/trade-journal/entries"
    />
  );
}
