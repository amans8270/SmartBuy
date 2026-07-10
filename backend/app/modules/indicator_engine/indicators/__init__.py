"""Indicator calculator implementations package.

Importing these modules triggers registry decorator registrations.
"""

from backend.app.modules.indicator_engine.indicators.trend import (
    EMACalculator,
    SMACalculator,
    VWAPCalculator,
    AnchoredVWAPCalculator,
    SuperTrendCalculator,
    IchimokuCalculator,
)
from backend.app.modules.indicator_engine.indicators.momentum import (
    RSICalculator,
    MACDCalculator,
    ROCCalculator,
    CCICalculator,
    StochasticRSICalculator,
    MomentumOscillatorCalculator,
)
from backend.app.modules.indicator_engine.indicators.volume import (
    OBVCalculator,
    RelativeVolumeCalculator,
    VolumeMACalculator,
    VolumeDeltaCalculator,
    AccumulationDistributionCalculator,
    MFICalculator,
)
from backend.app.modules.indicator_engine.indicators.volatility import (
    ATRCalculator,
    BollingerBandsCalculator,
    KeltnerChannelCalculator,
    HistoricalVolatilityCalculator,
    RealizedVolatilityCalculator,
    TrueRangeCalculator,
)
from backend.app.modules.indicator_engine.indicators.structure import (
    SwingHighCalculator,
    SwingLowCalculator,
    SupportResistanceCalculator,
    PivotPointsCalculator,
    PreviousHighLowCalculator,
    RangeWidthCalculator,
    OpeningRangeCalculator,
)
from backend.app.modules.indicator_engine.indicators.options import (
    OptionPCRCalculator,
    MaxPainCalculator,
    OptionGreeksCalculator,
    OIBuildUpCalculator,
)
from backend.app.modules.indicator_engine.indicators.liquidity import (
    LiquidityMetricsCalculator,
)
from backend.app.modules.indicator_engine.indicators.market_quality import (
    MarketQualityMetricsCalculator,
)

__all__ = [
    # Trend
    "EMACalculator",
    "SMACalculator",
    "VWAPCalculator",
    "AnchoredVWAPCalculator",
    "SuperTrendCalculator",
    "IchimokuCalculator",
    # Momentum
    "RSICalculator",
    "MACDCalculator",
    "ROCCalculator",
    "CCICalculator",
    "StochasticRSICalculator",
    "MomentumOscillatorCalculator",
    # Volume
    "OBVCalculator",
    "RelativeVolumeCalculator",
    "VolumeMACalculator",
    "VolumeDeltaCalculator",
    "AccumulationDistributionCalculator",
    "MFICalculator",
    # Volatility
    "ATRCalculator",
    "BollingerBandsCalculator",
    "KeltnerChannelCalculator",
    "HistoricalVolatilityCalculator",
    "RealizedVolatilityCalculator",
    "TrueRangeCalculator",
    # Structure
    "SwingHighCalculator",
    "SwingLowCalculator",
    "SupportResistanceCalculator",
    "PivotPointsCalculator",
    "PreviousHighLowCalculator",
    "RangeWidthCalculator",
    "OpeningRangeCalculator",
    # Options
    "OptionPCRCalculator",
    "MaxPainCalculator",
    "OptionGreeksCalculator",
    "OIBuildUpCalculator",
    # Liquidity
    "LiquidityMetricsCalculator",
    # Quality
    "MarketQualityMetricsCalculator",
]
