"use client";

import { config } from "@/lib/config";
import { SimpleModulePage } from "@/components/trading/simple-module";

export default function RegimePage() {
  const symbol = config.defaultSymbol;
  return (
    <SimpleModulePage
      title="Market Regime"
      subtitle={`${symbol} classification & confidence`}
      queryKey={["regime", symbol]}
      path={`/market-regime/${encodeURIComponent(symbol)}/5m/current-regime`}
    />
  );
}
