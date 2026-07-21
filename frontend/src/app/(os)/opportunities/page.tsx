"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function OpportunitiesPage() {
  return (
    <SimpleModulePage
      title="Trade Opportunities"
      subtitle="Scored setups from the strategy engine"
      queryKey={["opportunities", "current"]}
      path="/opportunities/current-opportunities"
    />
  );
}
