"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function ExecutionPage() {
  return (
    <SimpleModulePage
      title="Execution"
      subtitle="Orders and execution sessions"
      queryKey={["execution"]}
      path="/execution"
    />
  );
}
