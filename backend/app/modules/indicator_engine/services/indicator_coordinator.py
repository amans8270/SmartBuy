"""Technical indicator coordinator orchestrating calculations, cache, database, and event publishing."""

import time
import json
import asyncio
from datetime import datetime, UTC
from typing import Any
from uuid import uuid4
import structlog

from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.calculator.calculation_engine import CalculationEngine
from backend.app.modules.indicator_engine.cache.cache_manager import CacheManager
from backend.app.modules.indicator_engine.repositories.persistence_service import PersistenceService
from backend.app.modules.indicator_engine.publishers.indicator_publisher import IndicatorPublisher
from backend.app.modules.indicator_engine.health.health_service import IndicatorHealthService
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.indicator_engine.exceptions import DependencyException, CalculationException

from backend.app.modules.indicator_engine.schemas.entities import (
    IndicatorSet,
    IndicatorValue,
    TrendIndicators,
    MomentumIndicators,
    VolumeIndicators,
    VolatilityIndicators,
    LiquidityIndicators,
    MarketQuality,
    OptionIndicators,
)
from backend.app.modules.indicator_engine.indicators.options import (
    OptionPCRCalculator,
    MaxPainCalculator,
    OptionGreeksCalculator,
    OIBuildUpCalculator,
)
from backend.app.modules.market_data.domain.entities import OptionChain, Candle

logger = structlog.get_logger(__name__)


class IndicatorCoordinator:
    """Orchestrates calculations, database persistence, caching, and event notification."""

    def __init__(
        self,
        calculation_engine: CalculationEngine,
        cache_manager: CacheManager,
        persistence_service: PersistenceService,
        publisher: IndicatorPublisher,
        health_service: IndicatorHealthService,
        candle_repository: CandleRepository,
        market_data_service: Any,
    ) -> None:
        self._engine = calculation_engine
        self._cache = cache_manager
        self._db = persistence_service
        self._publisher = publisher
        self._health = health_service
        self._candles = candle_repository
        self._market_data = market_data_service

    async def calculate_all(self, symbol: str, timeframe: str) -> IndicatorSet:
        """Run calculations, save to cache and DB, and publish updates."""
        start_time = time.perf_counter()
        
        # 1. Fetch candles
        candles = await self._candles.get_recent(symbol=symbol, timeframe=timeframe, count=250)
        if not candles:
            raise ValueError(f"No candle history found for symbol {symbol} and timeframe {timeframe}")

        # 2. Get list of target indicators (all registered indicators except option ones)
        registered_names = [meta.name for meta in IndicatorRegistry.list_indicators()]
        # Filter out option indicators since they run on option chain updates
        targets = [
            name for name in registered_names 
            if name not in ["OptionPCR", "MaxPain", "OptionGreeks", "OIBuildUp"]
        ]

        try:
            # 3. Calculate indicators in parallel layers
            results = await self._engine.calculate(symbol, timeframe, candles, targets)
            
            # Record health metrics
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            total_values = sum(len(lst) for lst in results.values())
            self._health.record_calculation(duration_ms, total_values)

            latest_ts = candles[-1].timestamp

            # 4. Map outputs to domain schemas
            trend = self._map_trend(results)
            momentum = self._map_momentum(results)
            volume = self._map_volume(results)
            volatility = self._map_volatility(results)
            liquidity = self._map_liquidity(results)
            quality = self._map_quality(results, symbol, timeframe, latest_ts)

            # Flat indicators map for legacy backwards compatibility
            indicators_map = {name: vals[-1] for name, vals in results.items() if vals}

            ind_set = IndicatorSet(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=latest_ts,
                trend=trend,
                momentum=momentum,
                volume=volume,
                volatility=volatility,
                liquidity=liquidity,
                market_quality=quality,
                indicators=indicators_map,
            )

            # 5. Persist to Database asynchronously (fire-and-forget)
            asyncio.create_task(self._persist_indicators(results, quality))

            # 6. Cache to Redis synchronously before returning so callers see fresh data
            await self._cache_indicators(symbol, timeframe, results, quality)

            # 7. Publish to event bus
            await self._publisher.publish_indicators(symbol, timeframe, latest_ts, results)

            return ind_set

        except DependencyException as exc:
            self._health.record_dependency_failure()
            logger.exception("dependency_error_resolving_indicators", symbol=symbol, error=str(exc))
            raise
        except Exception as exc:
            self._health.record_calculation_failure()
            logger.exception("calculation_error_in_coordinator", symbol=symbol, error=str(exc))
            raise

    async def calculate_option_chain(
        self,
        symbol_or_chain: str | OptionChain,
        prev_chain: OptionChain | None = None
    ) -> OptionIndicators:
        """Calculate put-call ratio, max pain, open interest buildup, and option Greeks."""
        if isinstance(symbol_or_chain, str):
            chain = await self._market_data.get_option_chain(symbol_or_chain)
            if not chain:
                raise CalculationException(f"No option chain found for symbol: {symbol_or_chain}")
        else:
            chain = symbol_or_chain

        # PCR
        pcr_calc = OptionPCRCalculator()
        pcr_val = pcr_calc.calculate_chain(chain)[0]
        
        # Max Pain
        pain_calc = MaxPainCalculator()
        pain_val = pain_calc.calculate_chain(chain)[0]

        # OI Buildup
        buildup_calc = OIBuildUpCalculator()
        buildup_val = buildup_calc.calculate_chain(chain, prev_chain)[0]

        # Greeks
        greeks_calc = OptionGreeksCalculator()
        greeks_list = greeks_calc.calculate_greeks(chain)

        opt = OptionIndicators(
            symbol=chain.symbol,
            expiry=chain.expiry,
            timestamp=chain.snapshot_timestamp,
            pcr=pcr_val.metadata.get("pcr_oi"),
            oi_change=float(pcr_val.metadata.get("total_pe_oi", 0) - pcr_val.metadata.get("total_ce_oi", 0)),
            max_pain=pain_val.value,
            call_writing=float(pcr_val.metadata.get("total_ce_oi", 0)),
            put_writing=float(pcr_val.metadata.get("total_pe_oi", 0)),
            iv_rank=50.0,  # Proxy rank
            iv_percentile=50.0,
            oi_build_up=buildup_val.metadata.get("buildup_type"),
        )

        # Database persistence
        asyncio.create_task(self._db.save_option_indicators(opt))
        asyncio.create_task(self._db.save_greeks(greeks_list))

        # Caching
        pcr_key = f"indicator:{chain.symbol.upper()}:DAILY:OptionPCR"
        greeks_key = f"indicator:{chain.symbol.upper()}:DAILY:Greeks"
        
        asyncio.create_task(self._cache.set(pcr_key, json.dumps(opt.model_dump(), default=str)))
        asyncio.create_task(self._cache.set(greeks_key, json.dumps([g.model_dump() for g in greeks_list], default=str)))

        return opt

    async def _persist_indicators(self, results: dict[str, list[IndicatorValue]], quality: MarketQuality | None) -> None:
        """Helper to write all indicators to SQL Database."""
        try:
            for name, vals in results.items():
                if vals:
                    # Save version and output
                    await self._db.save_indicator_value(vals[-1], "1.0.0")
            if quality:
                await self._db.save_market_quality(quality)
        except Exception as exc:
            logger.error("persistence_failed_for_indicators", error=str(exc))

    async def _cache_indicators(
        self, symbol: str, timeframe: str, results: dict[str, list[IndicatorValue]], quality: MarketQuality | None
    ) -> None:
        """Helper to cache indicator values to Redis."""
        try:
            for name, vals in results.items():
                if vals:
                    key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{name}"
                    await self._cache.set(key, vals[-1].model_dump_json())
            if quality:
                key = f"indicator:{symbol.upper()}:{timeframe.upper()}:MarketQuality"
                await self._cache.set(key, quality.model_dump_json())
        except Exception as exc:
            logger.error("caching_failed_for_indicators", error=str(exc))

    # --- Mappings ---
    def _map_trend(self, results: dict[str, list[IndicatorValue]]) -> TrendIndicators:
        supertrend_val = results.get("SuperTrend")
        st_val = supertrend_val[-1].value if supertrend_val else None
        st_dir = supertrend_val[-1].metadata.get("direction_int") if supertrend_val else None

        ichimoku_val = results.get("Ichimoku")
        ichi_meta = ichimoku_val[-1].metadata if ichimoku_val else {}

        return TrendIndicators(
            ema_9=results.get("EMA_9")[-1].value if "EMA_9" in results else None,
            ema_20=results.get("EMA_20")[-1].value if "EMA_20" in results else None,
            ema_50=results.get("EMA_50")[-1].value if "EMA_50" in results else None,
            ema_100=results.get("EMA_100")[-1].value if "EMA_100" in results else None,
            ema_200=results.get("EMA_200")[-1].value if "EMA_200" in results else None,
            sma_20=results.get("SMA_20")[-1].value if "SMA_20" in results else None,
            sma_50=results.get("SMA_50")[-1].value if "SMA_50" in results else None,
            vwap=results.get("VWAP")[-1].value if "VWAP" in results else None,
            anchored_vwap=results.get("Anchored_VWAP")[-1].value if "Anchored_VWAP" in results else None,
            supertrend=st_val,
            supertrend_direction=st_dir,
            ichimoku_tenkan=ichi_meta.get("tenkan"),
            ichimoku_kijun=ichi_meta.get("kijun"),
            ichimoku_senkou_a=ichi_meta.get("senkou_a"),
            ichimoku_senkou_b=ichi_meta.get("senkou_b"),
            ichimoku_chikou=ichi_meta.get("chikou"),
        )

    def _map_momentum(self, results: dict[str, list[IndicatorValue]]) -> MomentumIndicators:
        macd_val = results.get("MACD")
        macd_meta = macd_val[-1].metadata if macd_val else {}

        return MomentumIndicators(
            rsi=results.get("RSI")[-1].value if "RSI" in results else None,
            macd_line=macd_meta.get("macd_line"),
            macd_signal=macd_meta.get("signal_line"),
            macd_histogram=macd_meta.get("histogram"),
            roc=results.get("ROC")[-1].value if "ROC" in results else None,
            cci=results.get("CCI")[-1].value if "CCI" in results else None,
            stoch_rsi=results.get("StochasticRSI")[-1].value if "StochasticRSI" in results else None,
            momentum_oscillator=results.get("MomentumOscillator")[-1].value if "MomentumOscillator" in results else None,
        )

    def _map_volume(self, results: dict[str, list[IndicatorValue]]) -> VolumeIndicators:
        return VolumeIndicators(
            obv=results.get("OBV")[-1].value if "OBV" in results else None,
            relative_volume=results.get("RelativeVolume")[-1].value if "RelativeVolume" in results else None,
            volume_ma=results.get("VolumeMA")[-1].value if "VolumeMA" in results else None,
            volume_delta=results.get("VolumeDelta")[-1].value if "VolumeDelta" in results else None,
            accumulation_distribution=results.get("AccumulationDistribution")[-1].value if "AccumulationDistribution" in results else None,
            money_flow_index=results.get("MFI")[-1].value if "MFI" in results else None,
        )

    def _map_volatility(self, results: dict[str, list[IndicatorValue]]) -> VolatilityIndicators:
        bb_val = results.get("BollingerBands")
        bb_meta = bb_val[-1].metadata if bb_val else {}

        kc_val = results.get("KeltnerChannel")
        kc_meta = kc_val[-1].metadata if kc_val else {}

        return VolatilityIndicators(
            atr=results.get("ATR")[-1].value if "ATR" in results else None,
            bollinger_upper=bb_meta.get("upper_band"),
            bollinger_middle=bb_meta.get("middle_band"),
            bollinger_lower=bb_meta.get("lower_band"),
            keltner_upper=kc_meta.get("upper_channel"),
            keltner_middle=kc_meta.get("middle_channel"),
            keltner_lower=kc_meta.get("lower_channel"),
            historical_volatility=results.get("HistoricalVolatility")[-1].value if "HistoricalVolatility" in results else None,
            realized_volatility=results.get("RealizedVolatility")[-1].value if "RealizedVolatility" in results else None,
            true_range=results.get("TrueRange")[-1].value if "TrueRange" in results else None,
        )

    def _map_liquidity(self, results: dict[str, list[IndicatorValue]]) -> LiquidityIndicators:
        liq_val = results.get("LiquidityMetrics")
        liq_meta = liq_val[-1].metadata if liq_val else {}

        return LiquidityIndicators(
            bid_ask_spread=liq_meta.get("bid_ask_spread"),
            depth_ratio=liq_meta.get("depth_ratio"),
            liquidity_score=liq_meta.get("liquidity_score"),
            slippage_estimate=liq_meta.get("slippage_estimate"),
            execution_quality_score=liq_meta.get("execution_quality_score"),
        )

    def _map_quality(
        self, results: dict[str, list[IndicatorValue]], symbol: str, timeframe: str, timestamp: datetime
    ) -> MarketQuality | None:
        mq_val = results.get("MarketQualityMetrics")
        if mq_val and mq_val[-1].metadata:
            meta = mq_val[-1].metadata
            return MarketQuality(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=timestamp,
                trend_strength=meta.get("trend_strength", 50.0),
                momentum_strength=meta.get("momentum_strength", 50.0),
                volatility_score=meta.get("volatility_score", 50.0),
                liquidity_score=meta.get("liquidity_score", 50.0),
                participation_score=meta.get("participation_score", 50.0),
                market_quality_score=meta.get("market_quality_score", 50.0),
            )
        return None
