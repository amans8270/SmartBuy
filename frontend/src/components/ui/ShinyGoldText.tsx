"use client";

import React from "react";

interface ShinyGoldTextProps {
  text: string;
  className?: string;
}

export const ShinyGoldText: React.FC<ShinyGoldTextProps> = ({ text, className = "" }) => {
  return <span className={`shiny-gold-text ${className}`}>{text}</span>;
};
