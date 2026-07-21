"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function StrategiesPage() {
  return (
    <SimpleModulePage
      title="Strategies"
      subtitle="Registry, rankings, and configurations"
      queryKey={["strategies"]}
      path="/strategies"
    />
  );
}
