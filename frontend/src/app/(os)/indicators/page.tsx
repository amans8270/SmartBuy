"use client";

import { config } from "@/lib/config";
import { SimpleModulePage } from "@/components/trading/simple-module";

export default function IndicatorsPage() {
  const symbol = config.defaultSymbol;
  return (
    <SimpleModulePage
      title="Indicators"
      subtitle={`${symbol} · 5m`}
      queryKey={["indicators", symbol, "5m"]}
      path={`/indicators/${encodeURIComponent(symbol)}/5m`}
    />
  );
}
