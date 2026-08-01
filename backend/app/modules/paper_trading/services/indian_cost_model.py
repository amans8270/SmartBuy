"""Realistic Indian F&O (NSE index-options) trading-cost model.

Varsity/backtesting discipline: net P&L must include every applicable charge,
otherwise paper results look better than live results by 2–4× the true cost
drag. Percentages are applied to premium turnover (buy/sell option premium).

Rates (NSE index options, 2026 regime):
  Brokerage   ₹20 flat per executed order (discount broker) × 2 legs
  STT         0.1% of premium on the SELL leg only (Oct 2024 revision)
  Exchange    0.035% of premium on both legs (NSE options transaction charges)
  SEBI        ₹10 per crore of total turnover (both legs)
  Stamp duty  ₹15 per crore of buy-side turnover
  GST         18% on (brokerage + exchange + SEBI)
"""

from dataclasses import dataclass

BROKERAGE_PER_ORDER = 20.0
STT_SELL_PCT = 0.0010
EXCHANGE_TXN_PCT = 0.00035
SEBI_PER_CRORE = 10.0
STAMP_BUY_PER_CRORE = 15.0
GST_PCT = 0.18
CRORE = 10_000_000.0


@dataclass(frozen=True)
class TradeCosts:
    brokerage: float
    stt: float
    exchange_txn: float
    sebi: float
    stamp: float
    gst: float
    total: float


def indian_option_round_trip_cost(
    buy_turnover: float,
    sell_turnover: float,
    brokerage_per_order: float = BROKERAGE_PER_ORDER,
) -> TradeCosts:
    """Compute the full statutory+brokerage cost of one round trip.

    buy_turnover / sell_turnover are premium values (price × quantity).
    One-sided legs may pass 0.0 (e.g. exit without a recorded buy).
    """
    buy_turnover = max(0.0, float(buy_turnover))
    sell_turnover = max(0.0, float(sell_turnover))

    legs = (buy_turnover > 0) + (sell_turnover > 0)
    brokerage = brokerage_per_order * max(legs, 1) if (buy_turnover or sell_turnover) else 0.0
    stt = STT_SELL_PCT * sell_turnover
    exchange = EXCHANGE_TXN_PCT * (buy_turnover + sell_turnover)
    sebi = SEBI_PER_CRORE * (buy_turnover + sell_turnover) / CRORE
    stamp = STAMP_BUY_PER_CRORE * buy_turnover / CRORE
    gst = GST_PCT * (brokerage + exchange + sebi)

    # Accounting convention: round each line item to paisa first, then total =
    # the exact sum of the displayed line items (ledger-consistent).
    parts = [
        round(brokerage, 2),
        round(stt, 2),
        round(exchange, 2),
        round(sebi, 2),
        round(stamp, 2),
        round(gst, 2),
    ]
    return TradeCosts(
        brokerage=parts[0],
        stt=parts[1],
        exchange_txn=parts[2],
        sebi=parts[3],
        stamp=parts[4],
        gst=parts[5],
        total=round(sum(parts), 2),
    )
