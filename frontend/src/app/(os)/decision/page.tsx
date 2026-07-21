"use client";

import { SimpleModulePage } from "@/components/trading/simple-module";

export default function DecisionPage() {
  return (
    <SimpleModulePage
      title="Decision"
      subtitle="Current recommendation & history"
      queryKey={["decision", "current"]}
      path="/decision/current-decision"
    />
  );
}
