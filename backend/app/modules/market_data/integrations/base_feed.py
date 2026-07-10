"""Base market data feed integration class."""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from backend.app.modules.market_data.domain.entities import OptionChainData, Tick


class BaseMarketFeed(ABC):
    """Contract for acquiring live market tick and option-chain data."""

    def __init__(self) -> None:
        self._tick_handlers: list[Callable[[Tick], Awaitable[None]]] = []
        self._option_chain_handlers: list[
            Callable[[OptionChainData], Awaitable[None]]
        ] = []

    def register_tick_handler(
        self, handler: Callable[[Tick], Awaitable[None]]
    ) -> None:
        """Register a callback for incoming ticks."""
        self._tick_handlers.append(handler)

    def register_option_chain_handler(
        self, handler: Callable[[OptionChainData], Awaitable[None]]
    ) -> None:
        """Register a callback for incoming option chains."""
        self._option_chain_handlers.append(handler)

    async def _trigger_tick(self, tick: Tick) -> None:
        for handler in self._tick_handlers:
            await handler(tick)

    async def _trigger_option_chain(self, option_chain: OptionChainData) -> None:
        for handler in self._option_chain_handlers:
            await handler(option_chain)

    @abstractmethod
    async def start(self) -> None:
        """Start acquiring data from the provider."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop acquiring data."""

    @abstractmethod
    async def subscribe_symbols(self, symbols: list[str]) -> None:
        """Subscribe to specific instruments."""
