"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function AnalyticsPage() {
  return (
    <SimpleModulePage
      title="Analytics"
      subtitle="Performance metrics"
      queryKey={["analytics"]}
      path="/analytics"
    />
  );
}
