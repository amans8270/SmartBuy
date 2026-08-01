"use client";

import React, { useEffect, useState } from "react";

interface StatCounterProps {
  value: string | number;
  label: string;
  sublabel?: string;
}

export const StatCounter: React.FC<StatCounterProps> = ({ value, label, sublabel }) => {
  const [displayValue, setDisplayValue] = useState<string>("0");

  useEffect(() => {
    // Smooth appearance animation
    const timeout = setTimeout(() => {
      setDisplayValue(String(value));
    }, 100);
    return () => clearTimeout(timeout);
  }, [value]);

  return (
    <div className="flex flex-col items-center justify-center p-4 text-center">
      <div className="shiny-gold-text text-3xl font-bold tracking-tight md:text-4xl">
        {displayValue}
      </div>
      <div className="mt-1 text-sm font-medium text-slate-300">{label}</div>
      {sublabel && <div className="text-xs text-amber-500/70">{sublabel}</div>}
    </div>
  );
};
