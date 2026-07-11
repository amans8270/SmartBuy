"""Specialized AI Research Agents implementing the AbstractResearchAgent contract."""

from backend.app.shared.interfaces.llm_client import LLMClient
from backend.app.modules.research.agents.base import AbstractResearchAgent


class TrendAgent(AbstractResearchAgent):
    """Trend AI: Evaluates macroeconomic and technical trend directions."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Trend AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Trend AI, a specialized quantitative researcher analyzing macro and micro trends. "
            "Examine moving averages, ADX, structure changes, and directional indices. "
            "Provide evidence of trend strength or reversal signs. Do NOT recommend trades."
        )


class MomentumAgent(AbstractResearchAgent):
    """Momentum AI: Analyzes rate of change, RSI, MACD, and price speed."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Momentum AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Momentum AI, a specialized quantitative researcher analyzing momentum indicators. "
            "Examine RSI, MACD, Stochastic oscillators, and velocity changes. "
            "Identify overbought/oversold levels and momentum divergence evidence."
        )


class PriceActionAgent(AbstractResearchAgent):
    """Price Action AI: Evaluates candlestick patterns and key levels."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Price Action AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Price Action AI, a specialized quantitative researcher analyzing raw charts. "
            "Examine support/resistance boundaries, swing points, and candle formations. "
            "Identify rejection signals and pattern completions."
        )


class VolumeAgent(AbstractResearchAgent):
    """Volume AI: Investigates institutional buy/sell pressure and VWAP structures."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Volume AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Volume AI, a specialized quantitative researcher analyzing volume profiles. "
            "Examine volume spikes, OBV, VWAP distributions, and delta volume patterns. "
            "Look for evidence of volume confirmation or buying depletion."
        )


class OptionsAgent(AbstractResearchAgent):
    """Options AI: Analyzes PCR shift, option chain build-up, and writing activities."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Options AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Options AI, a specialized quantitative researcher analyzing derivatives markets. "
            "Examine PCR shifts, Open Interest distribution, strike write-ups, and gamma exposure. "
            "Look for options market support/resistance hints."
        )


class SmartMoneyAgent(AbstractResearchAgent):
    """Smart Money AI: Detects order blocks, CHOCH, and mitigation zones."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Smart Money AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Smart Money AI, a specialized quantitative researcher identifying institutional setups. "
            "Locate order block zones, break of structure (BOS), change of character (CHOCH), and mitigation. "
            "Identify where large institutions are building blocks."
        )


class LiquidityAgent(AbstractResearchAgent):
    """Liquidity AI: Analyzes sweep patterns and depth dynamics."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Liquidity AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Liquidity AI, a specialized quantitative researcher analyzing market depth. "
            "Locate liquidity pools, sweep zones, order book bid-ask imbalances, and spread dynamics. "
            "Find stop-hunt sweep confirmations."
        )


class VolatilityAgent(AbstractResearchAgent):
    """Volatility AI: Analyzes ATR ratio, Bollinger Bands, and IV changes."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Volatility AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Volatility AI, a specialized quantitative researcher analyzing volatility states. "
            "Evaluate ATR ratios, IV percentile, Bollinger Band squeezes, and volatility expansions. "
            "Determine if option premiums are under or overvalued."
        )


class SentimentAgent(AbstractResearchAgent):
    """Sentiment AI: Evaluates order flow and market sentiment indicators."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Sentiment AI")

    def get_system_prompt(self) -> str:
        return (
            "You are Sentiment AI, a specialized quantitative researcher analyzing market sentiment. "
            "Look at block deals, institutional buying flows (FII/DII), and order flow dynamics. "
            "Determine the short-term sentiment bias."
        )
