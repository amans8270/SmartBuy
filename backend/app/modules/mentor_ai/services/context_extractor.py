"""Rule-based text context extractor for Mentor AI."""

import re
from typing import Literal, Optional

TradingBias = Literal["BULLISH", "BEARISH", "NEUTRAL"]


class ExtractedContext:
    """Dataclass holding context extraction results."""

    def __init__(
        self,
        bias: TradingBias,
        focus: str,
        avoid: str,
        watch_levels: list[float],
        confidence: float,
    ) -> None:
        self.bias = bias
        self.focus = focus
        self.avoid = avoid
        self.watch_levels = watch_levels
        self.confidence = confidence


class ContextExtractor:
    """Uses regex and keyword matching to parse trading intent from user messages."""

    def extract_context(self, message: str) -> ExtractedContext:
        """Parse natural language notes to build trading bias, focus, avoids, and levels."""
        text_lower = message.lower()

        # 1. Bias Logic
        bullish_keywords = ["bullish", "long", "upside", "buy the dip", "call"]
        bearish_keywords = ["bearish", "short", "downside", "weak", "put"]

        bull_hits = sum(1 for k in bullish_keywords if k in text_lower)
        bear_hits = sum(1 for k in bearish_keywords if k in text_lower)

        if bull_hits > bear_hits:
            bias: TradingBias = "BULLISH"
        elif bear_hits > bull_hits:
            bias = "BEARISH"
        else:
            bias = "NEUTRAL"

        # 2. Focus Logic
        focus_keywords = ["vwap", "breakout", "reversal", "ema", "supertrend"]
        found_focus = []
        for k in focus_keywords:
            if k in text_lower:
                if k == "vwap":
                    # Special check for "vwap bounce"
                    found_focus.append("VWAP Bounce" if "bounce" in text_lower else "VWAP")
                else:
                    found_focus.append(k.capitalize())
        focus = ", ".join(found_focus) if found_focus else "General Trading"

        # 3. Avoid Logic
        # Look for negative constraints after "avoid", "don't", "stay away from"
        avoid_patterns = [
            r'avoid\s+([^.,?!;]+)',
            r"don't\s+([^.,?!;]+)",
            r'stay\s+away\s+from\s+([^.,?!;]+)',
        ]
        found_avoid = []
        for pat in avoid_patterns:
            matches = re.findall(pat, text_lower)
            if matches:
                clean = matches[0].strip()
                for suffix in [" today", " now", " this week", " this session"]:
                    if clean.endswith(suffix):
                        clean = clean[:-len(suffix)].strip()
                found_avoid.append(clean)
        avoid = "; ".join(found_avoid) if found_avoid else "None"

        # 4. Watch Levels Extraction
        # Find floats or ints near keywords or comma-separated lists
        levels = []
        matches = re.findall(
            r'(?:support|resistance|level|levels|at|of)\s*(?:at|of|near)?\s*(\d+(?:\.\d+)?)',
            text_lower,
        )
        for m in matches:
            try:
                levels.append(float(m))
            except ValueError:
                pass

        # Also support comma-separated list like "levels 25050, 24900"
        matches_list = re.findall(
            r'(?:levels|at)\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)',
            text_lower,
        )
        for m in matches_list:
            for val in m:
                try:
                    levels.append(float(val))
                except ValueError:
                    pass

        # Deduplicate and sort levels
        watch_levels = sorted(list(set(levels)))

        # 5. Context Confidence Calculation
        # Increment confidence based on how many rules/keywords matched
        matched_keywords_count = (
            bull_hits
            + bear_hits
            + len(found_focus)
            + (1 if avoid != "None" else 0)
            + len(watch_levels)
        )
        confidence = min(100.0, float(matched_keywords_count * 20.0))

        return ExtractedContext(
            bias=bias,
            focus=focus,
            avoid=avoid,
            watch_levels=watch_levels,
            confidence=confidence,
        )
