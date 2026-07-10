"""Mentor AI context extraction unit tests."""

from backend.app.modules.mentor_ai.services.context_extractor import ContextExtractor


class TestContextExtractor:
    def setup_method(self) -> None:
        self.extractor = ContextExtractor()

    def test_extract_bullish_bias(self) -> None:
        context = self.extractor.extract_context("I think we are bullish today.")
        assert context.bias == "BULLISH"

        context_bearish = self.extractor.extract_context("Market looks weak and bearish.")
        assert context_bearish.bias == "BEARISH"

    def test_extract_levels_with_regex(self) -> None:
        context = self.extractor.extract_context(
            "Watch out for resistance at 25100 and support 24950."
        )
        assert context.watch_levels == [24950.0, 25100.0]

    def test_avoid_extraction(self) -> None:
        context = self.extractor.extract_context("Avoid range trades today.")
        assert context.avoid == "range trades"
