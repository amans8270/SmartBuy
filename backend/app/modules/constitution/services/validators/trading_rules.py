"""Immutable trading rules."""

from datetime import time, timedelta, timezone
from typing import ClassVar

from backend.app.modules.constitution.domain.entities import (
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory
from backend.app.modules.constitution.services.validators.base import (
    BaseRuleValidator,
    failed,
    passed,
)

_IST = timezone(timedelta(hours=5, minutes=30), name="IST")


class TradingRulesValidator(BaseRuleValidator):
    """Validate immutable trading rules."""

    category: ClassVar[RuleCategory] = RuleCategory.TRADING
    supported_symbols: ClassVar[frozenset[str]] = frozenset({"NIFTY", "BANKNIFTY", "SENSEX"})
    allowed_option_types: ClassVar[frozenset[str]] = frozenset({"CE", "PE"})
    buy_actions: ClassVar[frozenset[str]] = frozenset({"BUY", "B"})
    valid_account_modes: ClassVar[frozenset[str]] = frozenset({"PAPER", "LIVE"})

    def __init__(self, *, expected_account_mode: str = "PAPER") -> None:
        self._expected_account_mode = expected_account_mode.upper()

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return all trading-rule evaluations."""

        return [
            self._validate_one_active_position(context),
            self._validate_supported_market(context),
            self._validate_option_buying_only(context),
            self._validate_intraday_only(context),
            self._validate_manual_approval_required(context),
            self._validate_stop_loss_mandatory(context),
            self._validate_trading_window(context),
            self._validate_gap_opening_confirmation(context),
            self._validate_paper_live_mutual_exclusion(context),
            self._validate_decision_logging(context),
        ]

    def _validate_one_active_position(self, context: ValidationContext) -> RuleEvaluation:
        position = context.active_position
        if position is not None and position.status in {"OPEN", "ACTIVE"}:
            return failed(
                "RULE_1_ONE_ACTIVE_POSITION",
                self.category,
                "RULE_1_ONE_ACTIVE_POSITION",
                "A trade cannot be approved while an active position is open.",
            )
        return passed(
            "RULE_1_ONE_ACTIVE_POSITION",
            self.category,
            "No active position blocks this request.",
        )

    def _validate_supported_market(self, context: ValidationContext) -> RuleEvaluation:
        trade_request = context.trade_request
        if trade_request is None:
            return failed(
                "RULE_2_SUPPORTED_MARKET",
                self.category,
                "TRADE_REQUEST_REQUIRED",
                "Trade request is required to validate supported markets.",
            )
        if trade_request.symbol not in self.supported_symbols:
            return failed(
                "RULE_2_SUPPORTED_MARKET",
                self.category,
                "RULE_2_SUPPORTED_MARKET",
                f"Unsupported symbol {trade_request.symbol}.",
            )
        return passed(
            "RULE_2_SUPPORTED_MARKET",
            self.category,
            f"Symbol {trade_request.symbol} is supported.",
        )

    def _validate_option_buying_only(self, context: ValidationContext) -> RuleEvaluation:
        trade_request = context.trade_request
        if trade_request is None:
            return failed(
                "RULE_3_OPTION_BUYING_ONLY",
                self.category,
                "TRADE_REQUEST_REQUIRED",
                "Trade request is required to validate option buying.",
            )
        if (
            trade_request.option_type not in self.allowed_option_types
            or trade_request.action not in self.buy_actions
        ):
            return failed(
                "RULE_3_OPTION_BUYING_ONLY",
                self.category,
                "RULE_3_OPTION_BUYING_ONLY",
                "Only buying CE or PE options is permitted.",
            )
        return passed(
            "RULE_3_OPTION_BUYING_ONLY",
            self.category,
            "Trade request is option-buying only.",
        )

    def _validate_intraday_only(self, context: ValidationContext) -> RuleEvaluation:
        trade_request = context.trade_request
        if trade_request is None:
            return failed(
                "RULE_4_INTRADAY_ONLY",
                self.category,
                "TRADE_REQUEST_REQUIRED",
                "Trade request is required to validate product type.",
            )
        if trade_request.product_type != "MIS":
            return failed(
                "RULE_4_INTRADAY_ONLY",
                self.category,
                "RULE_4_INTRADAY_ONLY",
                "Only MIS intraday product type is permitted.",
            )
        return passed(
            "RULE_4_INTRADAY_ONLY",
            self.category,
            "Trade request is intraday.",
        )

    def _validate_manual_approval_required(self, _context: ValidationContext) -> RuleEvaluation:
        return passed(
            "RULE_5_MANUAL_APPROVAL_REQUIRED",
            self.category,
            "Manual approval gate is enforced by workflow after constitution validation.",
        )

    def _validate_stop_loss_mandatory(self, context: ValidationContext) -> RuleEvaluation:
        trade_request = context.trade_request
        if trade_request is None:
            return failed(
                "RULE_6_STOP_LOSS_MANDATORY",
                self.category,
                "TRADE_REQUEST_REQUIRED",
                "Trade request is required to validate stop-loss.",
            )
        if trade_request.stop_loss is None or trade_request.stop_loss <= 0:
            return failed(
                "RULE_6_STOP_LOSS_MANDATORY",
                self.category,
                "RULE_6_STOP_LOSS_MANDATORY",
                "A positive stop-loss is mandatory.",
            )
        return passed(
            "RULE_6_STOP_LOSS_MANDATORY",
            self.category,
            "Trade request has a positive stop-loss.",
        )

    def _validate_trading_window(self, context: ValidationContext) -> RuleEvaluation:
        market_status = context.market_status
        if market_status is None:
            return failed(
                "RULE_7_TRADING_WINDOW",
                self.category,
                "MARKET_STATUS_REQUIRED",
                "Market status is required to validate trading windows.",
            )
        if not market_status.is_open:
            return failed(
                "RULE_7_TRADING_WINDOW",
                self.category,
                "RULE_7_TRADING_WINDOW",
                "Market is closed.",
            )
        current_ist_time = market_status.current_time.astimezone(_IST).time()
        if not _is_within_trading_window(current_ist_time):
            return failed(
                "RULE_7_TRADING_WINDOW",
                self.category,
                "RULE_7_TRADING_WINDOW",
                "Current IST time is outside allowed trading windows.",
            )
        return passed(
            "RULE_7_TRADING_WINDOW",
            self.category,
            "Current IST time is within an allowed trading window.",
        )

    def _validate_gap_opening_confirmation(self, context: ValidationContext) -> RuleEvaluation:
        trade_request = context.trade_request
        if trade_request is None:
            return failed(
                "RULE_8_GAP_OPENING_CONFIRMATION",
                self.category,
                "TRADE_REQUEST_REQUIRED",
                "Trade request is required to validate gap opening confirmation.",
            )
        if trade_request.is_gap_opening and not trade_request.gap_confirmed:
            return failed(
                "RULE_8_GAP_OPENING_CONFIRMATION",
                self.category,
                "RULE_8_GAP_OPENING_CONFIRMATION",
                "Gap opening trades require confirmation.",
            )
        return passed(
            "RULE_8_GAP_OPENING_CONFIRMATION",
            self.category,
            "Gap opening confirmation rule is satisfied.",
        )

    def _validate_paper_live_mutual_exclusion(self, context: ValidationContext) -> RuleEvaluation:
        account_info = context.account_info
        if account_info is None:
            return failed(
                "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
                self.category,
                "ACCOUNT_INFO_REQUIRED",
                "Account info is required to validate account mode.",
            )
        if account_info.mode not in self.valid_account_modes:
            return failed(
                "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
                self.category,
                "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
                f"Invalid account mode {account_info.mode}.",
            )
        if account_info.mode != self._expected_account_mode:
            return failed(
                "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
                self.category,
                "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
                "Account mode does not match the configured constitution mode.",
            )
        return passed(
            "RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
            self.category,
            "Account mode is valid and matches configuration.",
        )

    def _validate_decision_logging(self, context: ValidationContext) -> RuleEvaluation:
        if not context.request_id.strip():
            return failed(
                "RULE_10_DECISION_LOGGING",
                self.category,
                "RULE_10_DECISION_LOGGING",
                "Request id is required for decision logging.",
            )
        return passed(
            "RULE_10_DECISION_LOGGING",
            self.category,
            "Request id is available for decision logging.",
        )


# CONNECTION POINT: Instead of hardcoded windows, this should call settings_service.get_trading_settings().allowed_windows
def _is_within_trading_window(current_time: time) -> bool:
    return (
        time(hour=9, minute=25) <= current_time <= time(hour=10)
        or time(hour=12, minute=30) <= current_time <= time(hour=13, minute=30)
        or time(hour=14, minute=50) <= current_time <= time(hour=15, minute=15)
    )
