"""Option Flow Classifier for Market Regime Engine."""

from backend.app.modules.market_regime.domain.enums import OptionFlowBias
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class OptionFlowClassifier:
    """Classifies option market flows into institutional patterns like buildup or aggressive writing."""

    def classify(self, context: RegimeContext) -> ClassifierResult:
        """Analyze PCR, OI Build-ups, Call/Put Writing to determine market bias."""
        try:
            # Fallback default values
            pcr = 1.0
            oi_change = 0.0
            call_writing_ratio = 1.0
            put_writing_ratio = 1.0
            flow_bias = OptionFlowBias.NEUTRAL

            # 1. Try to read from indicator_set's custom option indicators
            # OptionIndicators might be inside indicator_set or flat dict
            ind_options = context.indicator_set.indicators
            
            # Check option Indicators class if it exists (for option_indicators)
            pcr_val = ind_options.get("OptionPCR")
            if pcr_val is not None:
                pcr = pcr_val.value
            
            oi_change_val = ind_options.get("OIChange")
            if oi_change_val is not None:
                oi_change = oi_change_val.value

            call_writing_val = ind_options.get("CallWriting")
            if call_writing_val is not None:
                call_writing_ratio = call_writing_val.value

            put_writing_val = ind_options.get("PutWriting")
            if put_writing_val is not None:
                put_writing_ratio = put_writing_val.value

            # If option chain is available, recalculate or refine
            if context.option_chain:
                pcr = context.option_chain.pcr if context.option_chain.pcr is not None else pcr
                
                # Check call and put writing ratios based on volume or OI
                total_call_oi = sum(c.ce_oi for c in context.option_chain.calls)
                total_put_oi = sum(p.pe_oi for p in context.option_chain.puts)
                if total_call_oi > 0:
                    call_writing_ratio = float(total_call_oi)
                if total_put_oi > 0:
                    put_writing_ratio = float(total_put_oi)

            # Deduce flow bias
            confidence = 50.0
            if pcr > 1.5:
                flow_bias = OptionFlowBias.AGGRESSIVE_PUT_WRITING  # High PCR implies strong support (put writing)
                confidence = float(min(100.0, 50.0 + (pcr - 1.5) * 40.0))
            elif pcr < 0.6:
                flow_bias = OptionFlowBias.AGGRESSIVE_CALL_WRITING  # Low PCR implies heavy resistance (call writing)
                confidence = float(min(100.0, 50.0 + (0.6 - pcr) * 50.0))
            else:
                # Normal ranges, check call vs put writing strength
                ratio = put_writing_ratio / call_writing_ratio if call_writing_ratio > 0 else 1.0
                if ratio > 1.25:
                    flow_bias = OptionFlowBias.LONG_BUILDUP
                    confidence = float(min(100.0, 50.0 + (ratio - 1.25) * 30.0))
                elif ratio < 0.8:
                    flow_bias = OptionFlowBias.SHORT_BUILDUP
                    confidence = float(min(100.0, 50.0 + (0.8 - ratio) * 40.0))
                else:
                    flow_bias = OptionFlowBias.NEUTRAL
                    confidence = 50.0

            signals = {
                "pcr": pcr,
                "oi_change": oi_change,
                "call_writing_ratio": call_writing_ratio,
                "put_writing_ratio": put_writing_ratio,
                "flow_bias": flow_bias,
            }

            # Option flow bias doesn't suggest a primary regime directly, but consensus uses it
            return ClassifierResult(
                predicted_regime=None,
                confidence=confidence,
                signals=signals,
            )

        except Exception as exc:
            raise ClassificationException(f"OptionFlowClassifier failed: {exc}") from exc
