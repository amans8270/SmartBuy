"""Research Department service."""

import json
from collections import Counter
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_data.repositories.option_chain_repository import (
    OptionChainRepository,
)
from backend.app.modules.research.domain.entities import ResearchReport
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.research.services.analyzers.momentum import MomentumAnalyzer
from backend.app.modules.research.services.analyzers.options_chain import OptionsChainAnalyzer
from backend.app.modules.research.services.analyzers.price_action import PriceActionAnalyzer
from backend.app.modules.research.services.analyzers.trend import TrendAnalyzer
from backend.app.shared.events.research import ResearchCompleted, ResearchRequested

logger = structlog.get_logger(__name__)


class ResearchDepartment(EventSubscriber):
    """Orchestrates market research sub-analyzers and compiles consensus reports."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        candle_repository: CandleRepository,
        option_chain_repository: OptionChainRepository,
        research_repository: ResearchRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="research",
        )
        self._redis_manager = redis_manager
        self._candle_repository = candle_repository
        self._option_chain_repository = option_chain_repository
        self._research_repository = research_repository
        self._event_publisher = event_publisher

        # Instantiating analyzers
        self._trend_analyzer = TrendAnalyzer()
        self._momentum_analyzer = MomentumAnalyzer()
        self._options_analyzer = OptionsChainAnalyzer()
        self._price_action_analyzer = PriceActionAnalyzer()

    @handle(ResearchRequested)
    async def on_research_requested(self, event: ResearchRequested) -> None:
        """Handle research requests by analyzing indicators and publishing results."""
        symbol = event.symbol
        timeframe = event.timeframe
        correlation_id = event.correlation_id

        logger.info(
            "research_requested_received",
            symbol=symbol,
            timeframe=timeframe,
            correlation_id=str(correlation_id),
        )

        try:
            # 1. Gather input dataset
            data: dict[str, Any] = {}

            # Gather indicator values from Redis
            redis_client = self._redis_manager.client
            for name in ["EMA_9", "EMA_20", "EMA_50", "RSI", "MACD"]:
                key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{name}"
                cached = await redis_client.get(key)
                if cached:
                    try:
                        val_dict = json.loads(cached)
                        data[name] = val_dict.get("value")
                        if name == "MACD":
                            data["MACD"] = val_dict
                    except Exception as exc:
                        logger.warn("failed_to_parse_cached_indicator", key=key, error=str(exc))

            # Fetch Option Chain
            chain = await self._option_chain_repository.get_latest(symbol)
            if chain:
                total_put_oi = sum(p.pe_oi for p in chain.puts)
                total_call_oi = sum(c.ce_oi for c in chain.calls)
                data["put_oi"] = total_put_oi
                data["call_oi"] = total_call_oi
                data["pcr"] = chain.pcr
                data["max_pain"] = getattr(chain, "max_pain", None)
                data["calls_strikes"] = {c.strike: c.ce_oi for c in chain.calls}
                data["puts_strikes"] = {p.strike: p.pe_oi for p in chain.puts}

            # Fetch latest daily candles for price action high/low bounds
            daily_candles = await self._candle_repository.get_recent(symbol, "1D", 2)
            if len(daily_candles) >= 2:
                data["prev_day_high"] = daily_candles[-2].high
                data["prev_day_low"] = daily_candles[-2].low

            # Merge any parameters passed inside the event payload or metadata (allows test injection)
            for k, v in event.payload.items():
                data[k] = v
            if event.metadata:
                for k, v in event.metadata.items():
                    data[k] = v

            # 2. Run analyzers
            trend_res, momentum_res, options_res, pa_res = await self._run_analyzers(data)

            # 3. Vote overall bias
            votes: list[str] = []

            # Trend Vote
            votes.append(trend_res.direction)

            # Momentum Vote
            if momentum_res.rsi_value > 60:
                votes.append("BULLISH")
            elif momentum_res.rsi_value < 40:
                votes.append("BEARISH")
            else:
                votes.append("NEUTRAL")

            # Options PCR Vote
            if options_res.pcr_value > 1.2:
                votes.append("BULLISH")
            elif options_res.pcr_value < 0.8:
                votes.append("BEARISH")
            else:
                votes.append("NEUTRAL")

            # Price Action Vote
            votes.append(pa_res.structure)

            # Calculate majority
            counter = Counter(votes)
            majority_bias, agreement_count = counter.most_common(1)[0]
            confidence_score = (agreement_count / len(votes)) * 100.0

            # 4. Compile Evidence List
            supporting: list[str] = []
            conflicting: list[str] = []

            # Check Trend Evidence
            if trend_res.direction == majority_bias:
                supporting.append(f"EMA alignment is {trend_res.ema_alignment}")
            elif trend_res.direction != "NEUTRAL" and majority_bias != "NEUTRAL":
                conflicting.append(f"EMA alignment is {trend_res.ema_alignment}")

            # Check Momentum Evidence
            if majority_bias == "BULLISH":
                if momentum_res.rsi_value > 60:
                    supporting.append(f"RSI is bullish ({momentum_res.rsi_value:.1f})")
                elif momentum_res.rsi_value < 40:
                    conflicting.append(f"RSI is bearish ({momentum_res.rsi_value:.1f})")
                if momentum_res.macd_signal > 0:
                    supporting.append("MACD histogram is positive")
                elif momentum_res.macd_signal < 0:
                    conflicting.append("MACD histogram is negative")
            elif majority_bias == "BEARISH":
                if momentum_res.rsi_value < 40:
                    supporting.append(f"RSI is bearish ({momentum_res.rsi_value:.1f})")
                elif momentum_res.rsi_value > 60:
                    conflicting.append(f"RSI is bullish ({momentum_res.rsi_value:.1f})")
                if momentum_res.macd_signal < 0:
                    supporting.append("MACD histogram is negative")
                elif momentum_res.macd_signal > 0:
                    conflicting.append("MACD histogram is positive")

            # Check Overbought/Oversold indicators
            if momentum_res.overbought_oversold == "OVERBOUGHT":
                conflicting.append("RSI is overbought (> 80)")
            elif momentum_res.overbought_oversold == "OVERSOLD":
                conflicting.append("RSI is oversold (< 20)")

            # Check Options PCR Evidence
            if options_res.pcr_value > 1.2:
                if majority_bias == "BULLISH":
                    supporting.append(f"PCR > 1.2 ({options_res.pcr_value:.2f})")
                elif majority_bias == "BEARISH":
                    conflicting.append(f"PCR > 1.2 ({options_res.pcr_value:.2f})")
            elif options_res.pcr_value < 0.8:
                if majority_bias == "BEARISH":
                    supporting.append(f"PCR < 0.8 ({options_res.pcr_value:.2f})")
                elif majority_bias == "BULLISH":
                    conflicting.append(f"PCR < 0.8 ({options_res.pcr_value:.2f})")

            # Check Price Action Evidence
            if pa_res.structure == majority_bias:
                supporting.append(f"Price Action structure is {pa_res.structure.lower()}")
            elif pa_res.structure != "NEUTRAL" and majority_bias != "NEUTRAL":
                conflicting.append(f"Price Action structure is {pa_res.structure.lower()}")

            # 5. Compile and Save Report
            report = ResearchReport(
                correlation_id=correlation_id,
                overall_bias=majority_bias,  # type: ignore[arg-type]
                confidence_score=confidence_score,
                trend_analysis=trend_res,
                momentum_analysis=momentum_res,
                options_analysis=options_res,
                price_action_analysis=pa_res,
                supporting_evidence=supporting,
                conflicting_evidence=conflicting,
            )

            await self._research_repository.save(report)
            logger.info(
                "research_report_compiled",
                report_id=str(report.report_id),
                correlation_id=str(correlation_id),
                overall_bias=majority_bias,
                confidence=confidence_score,
            )

            # 6. Publish Event
            completed_event = ResearchCompleted(
                correlation_id=correlation_id,
                symbol=symbol,
                analyses_completed=["trend", "momentum", "options_chain", "price_action"],
                overall_signal=majority_bias,
                overall_confidence=confidence_score,
            )
            await self._event_publisher.publish(completed_event)

        except Exception as exc:
            logger.error("research_compilation_failed", correlation_id=str(correlation_id), error=str(exc))
            raise

    async def _run_analyzers(self, data: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
        import asyncio

        # Gather in parallel
        return await asyncio.gather(
            self._trend_analyzer.analyze(data),
            self._momentum_analyzer.analyze(data),
            self._options_analyzer.analyze(data),
            self._price_action_analyzer.analyze(data),
        )
