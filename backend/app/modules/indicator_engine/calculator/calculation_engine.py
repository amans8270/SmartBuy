"""Calculation engine orchestrating parallel topological indicator execution."""

import asyncio
from datetime import datetime
import structlog
from backend.app.modules.indicator_engine.exceptions import CalculationException
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.calculator.dependency_resolver import DependencyResolver
from backend.app.modules.indicator_engine.validators.indicator_validator import IndicatorValidator
from backend.app.modules.market_data.domain.entities import Candle

logger = structlog.get_logger(__name__)


class CalculationEngine:
    """Orchestrates technical and quantitative indicator execution in parallel layers."""

    @classmethod
    def get_execution_layers(cls, target_indicators: list[str]) -> list[list[str]]:
        """Group topological order into independent layers for parallel execution."""
        topo_order = DependencyResolver.resolve(target_indicators)
        
        deps = {}
        in_degree = {}
        for name in topo_order:
            meta = IndicatorRegistry.get_metadata(name)
            deps[name] = list(meta.dependencies) if meta else []
            in_degree[name] = len(deps[name])

        layers = []
        # Find nodes with 0 in-degree in the target set
        visited = set()
        
        while len(visited) < len(topo_order):
            layer = []
            for name in topo_order:
                if name in visited:
                    continue
                # If all dependencies are already visited
                if all(dep in visited for dep in deps[name]):
                    layer.append(name)
            
            if not layer:
                # Should not happen due to cycle checks in resolver
                raise CalculationException("Cycle detected or resolution stuck in calculation layers.")
                
            layers.append(layer)
            visited.update(layer)

        return layers

    async def calculate(
        self,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        target_indicators: list[str],
    ) -> dict[str, list[IndicatorValue]]:
        """Calculate a batch of indicators using parallel execution layers.

        Returns:
            dict[str, list[IndicatorValue]]: Mapping from indicator name to its calculated series.
        """
        # Get execution layers
        layers = self.get_execution_layers(target_indicators)
        
        # Store full series for each calculated indicator to pass to dependents
        calculated_series: dict[str, list[float]] = {}
        results: dict[str, list[IndicatorValue]] = {}

        for layer in layers:
            # Execute all indicators in the current layer concurrently
            tasks = [
                self._calculate_single(
                    name, symbol, timeframe, candles, calculated_series
                )
                for name in layer
            ]
            
            layer_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for name, res in zip(layer, layer_results):
                if isinstance(res, Exception):
                    logger.error(
                        "indicator_calculation_failed_in_layer",
                        indicator=name,
                        error=str(res),
                    )
                    raise CalculationException(
                        f"Failed to calculate indicator '{name}': {str(res)}"
                    ) from res
                
                results[name] = res
                # Store the float values for dependencies (aligning list size to candles)
                # For indicators returning metadata (e.g. MACD, Ichimoku), value is primary
                calculated_series[name] = [val.value for val in res]

        return results

    async def _calculate_single(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_series: dict[str, list[float]],
    ) -> list[IndicatorValue]:
        """Calculates a single indicator and validates inputs/outputs."""
        meta = IndicatorRegistry.get_metadata(name)
        if not meta:
            raise CalculationException(f"Indicator '{name}' is not registered.")

        # Validate inputs
        IndicatorValidator.validate_inputs(name, candles, meta.required_history)

        calc_cls = IndicatorRegistry.get_calculator(name)
        if not calc_cls:
            raise CalculationException(f"Calculator class not found for indicator '{name}'.")

        # Instantiate calculator
        calculator = calc_cls()
        
        # Calculate (run in executor if heavy numpy calculations, but standard pandas is fast)
        loop = asyncio.get_running_loop()
        
        def run_calc():
            return calculator.calculate(
                name, symbol, timeframe, candles, calculated_series
            )

        res = await loop.run_in_executor(None, run_calc)

        # Validate outputs
        for val in res:
            IndicatorValidator.validate_output(val.name, val.value, val.timestamp)

        return res
