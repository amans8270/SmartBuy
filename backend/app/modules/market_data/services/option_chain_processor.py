"""Option-chain processing service."""

from datetime import date, datetime, timezone
import math
from uuid import uuid4
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_data.domain.entities import OptionChainData, OptionData
from backend.app.modules.market_data.repositories.option_chain_repository import (
    OptionChainRepository,
)
from backend.app.shared.events.market import OptionChainUpdated

logger = structlog.get_logger(__name__)


class OptionChainProcessor:
    """Validate, enrich (Greeks, PCR, moneyness), and store option chains."""

    def __init__(
        self,
        option_chain_repository: OptionChainRepository,
        event_publisher: EventPublisher,
    ) -> None:
        self._option_chain_repository = option_chain_repository
        self._event_publisher = event_publisher

    async def process_option_chain(
        self,
        symbol: str,
        expiry: date,
        underlying_price: float,
        calls_raw: list[dict],
        puts_raw: list[dict],
        snapshot_timestamp: datetime,
    ) -> OptionChainData:
        """Process, calculate greeks/pcr/moneyness, persist, and publish event."""
        # Ensure UTC timezone
        if snapshot_timestamp.tzinfo is None:
            snapshot_timestamp = snapshot_timestamp.replace(tzinfo=timezone.utc)
        else:
            snapshot_timestamp = snapshot_timestamp.astimezone(timezone.utc)

        # 1. Identify ATM Strike
        strike_prices = list(
            sorted(list({float(x["strike"]) for x in (calls_raw + puts_raw)}))
        )
        if not strike_prices:
            raise ValueError("No strike prices provided in option chain")

        atm_strike = min(strike_prices, key=lambda s: abs(s - underlying_price))

        processed_calls = []
        processed_puts = []

        total_ce_oi = 0
        total_pe_oi = 0

        # Process Calls
        for c in calls_raw:
            strike = float(c["strike"])
            ce_oi = int(c.get("ce_oi", 0) or 0)
            total_ce_oi += ce_oi

            # Calculate Greeks if not provided
            greeks = _get_or_calculate_greeks(
                underlying_price,
                strike,
                expiry,
                snapshot_timestamp,
                is_call=True,
                iv=c.get("iv"),
                delta=c.get("delta"),
                gamma=c.get("gamma"),
                theta=c.get("theta"),
                vega=c.get("vega"),
            )

            # Determine Moneyness
            if strike == atm_strike:
                moneyness = "ATM"
            elif strike < underlying_price:
                moneyness = "ITM"
            else:
                moneyness = "OTM"

            processed_calls.append(
                OptionData(
                    strike=strike,
                    ce_price=c.get("ce_price"),
                    pe_price=c.get("pe_price"),
                    ce_oi=ce_oi,
                    pe_oi=int(c.get("pe_oi", 0) or 0),
                    ce_volume=int(c.get("ce_volume", 0) or 0),
                    pe_volume=int(c.get("pe_volume", 0) or 0),
                    iv=c.get("iv"),
                    delta=greeks.get("delta"),
                    gamma=greeks.get("gamma"),
                    theta=greeks.get("theta"),
                    vega=greeks.get("vega"),
                    moneyness=moneyness,
                )
            )

        # Process Puts
        for p in puts_raw:
            strike = float(p["strike"])
            pe_oi = int(p.get("pe_oi", 0) or 0)
            total_pe_oi += pe_oi

            # Calculate Greeks if not provided
            greeks = _get_or_calculate_greeks(
                underlying_price,
                strike,
                expiry,
                snapshot_timestamp,
                is_call=False,
                iv=p.get("iv"),
                delta=p.get("delta"),
                gamma=p.get("gamma"),
                theta=p.get("theta"),
                vega=p.get("vega"),
            )

            # Determine Moneyness
            if strike == atm_strike:
                moneyness = "ATM"
            elif strike > underlying_price:
                moneyness = "ITM"
            else:
                moneyness = "OTM"

            processed_puts.append(
                OptionData(
                    strike=strike,
                    ce_price=p.get("ce_price"),
                    pe_price=p.get("pe_price"),
                    ce_oi=int(p.get("ce_oi", 0) or 0),
                    pe_oi=pe_oi,
                    ce_volume=int(p.get("ce_volume", 0) or 0),
                    pe_volume=int(p.get("pe_volume", 0) or 0),
                    iv=p.get("iv"),
                    delta=greeks.get("delta"),
                    gamma=greeks.get("gamma"),
                    theta=greeks.get("theta"),
                    vega=greeks.get("vega"),
                    moneyness=moneyness,
                )
            )

        # Calculate PCR
        pcr = total_pe_oi / total_ce_oi if total_ce_oi > 0 else 0.0

        option_chain = OptionChainData(
            symbol=symbol,
            expiry=expiry,
            strike_prices=strike_prices,
            calls=processed_calls,
            puts=processed_puts,
            snapshot_timestamp=snapshot_timestamp,
            underlying_price=underlying_price,
            pcr=pcr,
            atm_strike=atm_strike,
        )

        # Save to database
        await self._option_chain_repository.save(option_chain)

        # Publish event
        event = OptionChainUpdated(
            correlation_id=uuid4(),
            symbol=symbol,
            expiry=expiry.isoformat(),
            strike_count=len(strike_prices),
            underlying_price=underlying_price,
            snapshot_timestamp=snapshot_timestamp.isoformat(),
        )
        await self._event_publisher.publish(event)

        return option_chain


def _get_or_calculate_greeks(
    underlying: float,
    strike: float,
    expiry: date,
    current_time: datetime,
    is_call: bool,
    iv: float | None = None,
    delta: float | None = None,
    gamma: float | None = None,
    theta: float | None = None,
    vega: float | None = None,
) -> dict[str, float | None]:
    # If all provided, return them
    if (
        delta is not None
        and gamma is not None
        and theta is not None
        and vega is not None
    ):
        return {
            "delta": delta,
            "gamma": gamma,
            "theta": theta,
            "vega": vega,
        }

    # Otherwise calculate Black-Scholes Greeks
    # Risk-free rate at 5%
    r = 0.05
    # Calculate time to expiration
    expiry_dt = datetime.combine(expiry, datetime.min.time(), tzinfo=timezone.utc)
    seconds_to_expiry = (expiry_dt - current_time).total_seconds()
    if seconds_to_expiry <= 0:
        # At expiration
        if is_call:
            d_val = 1.0 if underlying > strike else 0.0
        else:
            d_val = -1.0 if underlying < strike else 0.0
        return {"delta": d_val, "gamma": 0.0, "theta": 0.0, "vega": 0.0}

    # Minimum of 1 hour to avoid division by zero
    t = max(seconds_to_expiry, 3600.0) / (365.0 * 24.0 * 3600.0)
    sigma = iv if (iv is not None and iv > 0) else 0.15

    try:
        d1 = (math.log(underlying / strike) + (r + (sigma**2) / 2.0) * t) / (
            sigma * math.sqrt(t)
        )
        d2 = d1 - sigma * math.sqrt(t)

        def norm_cdf(x: float) -> float:
            return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

        def norm_pdf(x: float) -> float:
            return math.exp(-0.5 * x**2) / math.sqrt(2.0 * math.pi)

        n_d1 = norm_cdf(d1)
        pdf_d1 = norm_pdf(d1)

        if is_call:
            g_delta = n_d1
            g_theta = (
                (-underlying * pdf_d1 * sigma) / (2.0 * math.sqrt(t))
                - r * strike * math.exp(-r * t) * norm_cdf(d2)
            )
        else:
            g_delta = n_d1 - 1.0
            g_theta = (
                (-underlying * pdf_d1 * sigma) / (2.0 * math.sqrt(t))
                + r * strike * math.exp(-r * t) * norm_cdf(-d2)
            )

        g_gamma = pdf_d1 / (underlying * sigma * math.sqrt(t))
        g_vega = underlying * pdf_d1 * math.sqrt(t)

        # Scale theta to per-day basis
        g_theta = g_theta / 365.0

        return {
            "delta": delta if delta is not None else g_delta,
            "gamma": gamma if gamma is not None else g_gamma,
            "theta": theta if theta is not None else g_theta,
            "vega": vega if vega is not None else g_vega,
        }
    except Exception:
        # Fallback if math error
        return {
            "delta": delta,
            "gamma": gamma,
            "theta": theta,
            "vega": vega,
        }
