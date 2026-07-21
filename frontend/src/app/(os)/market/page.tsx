"use client";

import { config } from "@/lib/config";
import { SimpleModulePage } from "@/components/trading/simple-module";

export default function MarketPage() {
  return (
    <SimpleModulePage
      title="Market Data"
      subtitle={`Snapshot · ${config.defaultSymbol}`}
      queryKey={["market", "snapshot", config.defaultSymbol]}
      path={`/market-data/snapshot?symbol=${encodeURIComponent(config.defaultSymbol)}`}
    />
  );
}
