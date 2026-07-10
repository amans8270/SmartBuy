"""Option indicators and Greeks implementation (PCR, Max Pain, IV Rank/Percentile, Black-Scholes Greeks)."""

import math
from datetime import date, datetime, UTC
import numpy as np
import pandas as pd
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue, GreeksData
from backend.app.modules.market_data.domain.entities import OptionChain, OptionData


def norm_cdf(x: float) -> float:
    """Standard normal cumulative distribution function (CDF)."""
    try:
        return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0
    except (ValueError, OverflowError):
        return 1.0 if x > 0 else 0.0


def norm_pdf(x: float) -> float:
    """Standard normal probability density function (PDF)."""
    try:
        return math.exp(-0.5 * x**2) / math.sqrt(2.0 * math.pi)
    except (ValueError, OverflowError):
        return 0.0


def calculate_bs_greeks(
    s: float,
    k: float,
    t: float,
    r: float,
    sigma: float,
    option_type: str,
) -> dict[str, float]:
    """Calculate Black-Scholes Greeks for a call or put option.

    Parameters:
        s: Underlying stock price
        k: Option strike price
        t: Time to expiration in years (e.g. days/365)
        r: Risk-free interest rate (e.g. 0.07 for 7%)
        sigma: Implied volatility (e.g. 0.20 for 20%)
        option_type: "CALL" or "PUT"
    """
    # Guard against invalid inputs
    if s <= 0 or k <= 0 or t <= 0 or sigma <= 0:
        return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "rho": 0.0}

    try:
        d1 = (math.log(s / k) + (r + 0.5 * sigma**2) * t) / (sigma * math.sqrt(t))
        d2 = d1 - sigma * math.sqrt(t)

        pdf_d1 = norm_pdf(d1)
        cdf_d1 = norm_cdf(d1)
        cdf_d2 = norm_cdf(d2)

        gamma = pdf_d1 / (s * sigma * math.sqrt(t))
        vega = s * math.sqrt(t) * pdf_d1

        if option_type.upper() == "CALL":
            delta = cdf_d1
            theta = (
                -(s * pdf_d1 * sigma) / (2.0 * math.sqrt(t))
                - r * k * math.exp(-r * t) * cdf_d2
            )
            rho = k * t * math.exp(-r * t) * cdf_d2
        else:
            delta = cdf_d1 - 1.0
            theta = (
                -(s * pdf_d1 * sigma) / (2.0 * math.sqrt(t))
                + r * k * math.exp(-r * t) * norm_cdf(-d2)
            )
            rho = -k * t * math.exp(-r * t) * norm_cdf(-d2)

        return {
            "delta": float(delta),
            "gamma": float(gamma),
            "theta": float(theta),
            "vega": float(vega),
            "rho": float(rho),
        }
    except Exception:
        return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "rho": 0.0}


@IndicatorRegistry.register("OptionPCR", "1.0.0", ["calls", "puts"], 1, ["1M", "5M", "15M", "DAILY"])
class OptionPCRCalculator:
    """Put-Call Ratio (PCR) calculator based on volume and OI."""

    def calculate_chain(self, chain: OptionChain) -> list[IndicatorValue]:
        # Sum CE and PE volume/OI across all strikes
        total_ce_volume = sum(c.ce_volume for c in chain.calls)
        total_pe_volume = sum(p.pe_volume for p in chain.puts)
        total_ce_oi = sum(c.ce_oi for c in chain.calls)
        total_pe_oi = sum(p.pe_oi for p in chain.puts)

        pcr_vol = total_pe_volume / total_ce_volume if total_ce_volume > 0 else 1.0
        pcr_oi = total_pe_oi / total_ce_oi if total_ce_oi > 0 else 1.0

        # Primary value is PCR OI
        return [
            IndicatorValue(
                name="OptionPCR",
                value=float(pcr_oi),
                timestamp=chain.snapshot_timestamp,
                symbol=chain.symbol,
                timeframe="DAILY",
                metadata={
                    "pcr_volume": float(pcr_vol),
                    "pcr_oi": float(pcr_oi),
                    "total_ce_oi": int(total_ce_oi),
                    "total_pe_oi": int(total_pe_oi),
                },
            )
        ]


@IndicatorRegistry.register("MaxPain", "1.0.0", ["calls", "puts"], 1, ["1M", "5M", "15M", "DAILY"])
class MaxPainCalculator:
    """Option Max Pain strike price calculator."""

    def calculate_chain(self, chain: OptionChain) -> list[IndicatorValue]:
        if not chain.strike_prices:
            return []

        # Find the strike price that minimizes option buyers' total payoff (maximizes option sellers' value)
        strikes = chain.strike_prices
        
        # Ce OI and Pe OI map
        ce_oi_map = {c.strike: c.ce_oi for c in chain.calls}
        pe_oi_map = {p.strike: p.pe_oi for p in chain.puts}

        min_pain = float("inf")
        max_pain_strike = strikes[0]

        for k in strikes:
            total_payoff = 0.0
            for s in strikes:
                # Call payoff if underlying S > strike K
                if s > k:
                    ce_oi = ce_oi_map.get(s, 0)
                    total_payoff += (s - k) * ce_oi
                # Put payoff if underlying S < strike K
                if s < k:
                    pe_oi = pe_oi_map.get(s, 0)
                    total_payoff += (k - s) * pe_oi
            
            if total_payoff < min_pain:
                min_pain = total_payoff
                max_pain_strike = k

        return [
            IndicatorValue(
                name="MaxPain",
                value=float(max_pain_strike),
                timestamp=chain.snapshot_timestamp,
                symbol=chain.symbol,
                timeframe="DAILY",
            )
        ]


@IndicatorRegistry.register("OptionGreeks", "1.0.0", ["calls", "puts"], 1, ["1M", "5M", "15M", "DAILY"])
class OptionGreeksCalculator:
    """Options Greeks calculation engine for call/put options in chain."""

    def calculate_greeks(self, chain: OptionChain) -> list[GreeksData]:
        greeks_list = []
        underlying = chain.underlying_price
        
        # Calculate time to expiry (T) assuming standard 7 days or date diff
        today = datetime.now(UTC).date()
        days_to_expiry = max(1, (chain.expiry - today).days)
        t = days_to_expiry / 365.0
        r = 0.07  # Assume 7% risk free rate
        
        # Process calls
        for c in chain.calls:
            iv = c.iv if c.iv is not None and c.iv > 0 else 0.20
            greeks = calculate_bs_greeks(underlying, c.strike, t, r, iv, "CALL")
            greeks_list.append(
                GreeksData(
                    symbol=chain.symbol,
                    strike_price=c.strike,
                    option_type="CALL",
                    timestamp=chain.snapshot_timestamp,
                    **greeks
                )
            )

        # Process puts
        for p in chain.puts:
            iv = p.iv if p.iv is not None and p.iv > 0 else 0.20
            greeks = calculate_bs_greeks(underlying, p.strike, t, r, iv, "PUT")
            greeks_list.append(
                GreeksData(
                    symbol=chain.symbol,
                    strike_price=p.strike,
                    option_type="PUT",
                    timestamp=chain.snapshot_timestamp,
                    **greeks
                )
            )

        return greeks_list


@IndicatorRegistry.register("OIBuildUp", "1.0.0", ["calls", "puts"], 1, ["1M", "5M", "15M", "DAILY"])
class OIBuildUpCalculator:
    """Option Open Interest (OI) Build-up classification engine."""

    def calculate_chain(
        self, chain: OptionChain, prev_chain: OptionChain | None = None
    ) -> list[IndicatorValue]:
        if prev_chain is None:
            # Default to LONG_BUILDUP if no history
            buildup = "LONG_BUILDUP"
        else:
            price_change = chain.underlying_price - prev_chain.underlying_price
            
            # Sum current vs prev total OI
            curr_oi = sum(c.ce_oi for c in chain.calls) + sum(p.pe_oi for p in chain.puts)
            prev_oi = sum(c.ce_oi for c in prev_chain.calls) + sum(p.pe_oi for p in prev_chain.puts)
            oi_change = curr_oi - prev_oi

            if price_change >= 0 and oi_change >= 0:
                buildup = "LONG_BUILDUP"
            elif price_change < 0 and oi_change >= 0:
                buildup = "SHORT_BUILDUP"
            elif price_change >= 0 and oi_change < 0:
                buildup = "SHORT_COVERING"
            else:
                buildup = "LONG_UNWINDING"

        # Output a numerical mapping: 1=LB, 2=SB, 3=SC, 4=LU
        mapping = {
            "LONG_BUILDUP": 1.0,
            "SHORT_BUILDUP": 2.0,
            "SHORT_COVERING": 3.0,
            "LONG_UNWINDING": 4.0,
        }

        return [
            IndicatorValue(
                name="OIBuildUp",
                value=mapping[buildup],
                timestamp=chain.snapshot_timestamp,
                symbol=chain.symbol,
                timeframe="DAILY",
                metadata={"buildup_type": buildup},
            )
        ]
