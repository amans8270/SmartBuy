"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function RiskPage() {
  return (
    <SimpleModulePage
      title="Risk"
      subtitle="Daily loss usage and remaining capacity"
      queryKey={["risk", "daily"]}
      path="/risk/daily-status"
    />
  );
}
