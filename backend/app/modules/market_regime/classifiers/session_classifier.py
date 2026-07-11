"""Session Classifier for Market Regime Engine."""

from datetime import datetime, time
from zoneinfo import ZoneInfo
from typing import Tuple

from backend.app.modules.market_regime.domain.enums import MarketRegime, TradingSession
from backend.app.modules.market_regime.domain.entities import SessionInfo
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class SessionClassifier:
    """Classifies the current time of day into Indian market segments and detects Expiry Day."""

    def __init__(self) -> None:
        self._tz = ZoneInfo("Asia/Kolkata")

    def classify(self, timestamp: datetime, expiry_date: str | None = None) -> Tuple[SessionInfo, MarketRegime | None]:
        """Determine session type and check if it's expiry day (Thursday or matches option chain expiry)."""
        try:
            # Convert timestamp to IST timezone
            ist_dt = timestamp.astimezone(self._tz)
            ist_time = ist_dt.time()
            ist_date = ist_dt.date()

            # Check if it is Expiry Day:
            # Standard NSE expiry is Thursday (weekday() == 3)
            # Or if option chain expiry date matches today's date
            is_expiry = (ist_dt.weekday() == 3)
            if expiry_date:
                try:
                    from datetime import date
                    exp_date = datetime.strptime(expiry_date, "%Y-%m-%d").date()
                    if exp_date == ist_date:
                        is_expiry = True
                except Exception:
                    pass

            # Define time bounds in IST
            t_open_start = time(9, 15)
            t_open_end = time(9, 30)
            t_morning_end = time(11, 30)
            t_mid_end = time(13, 0)
            t_lunch_end = time(13, 45)
            t_afternoon_end = time(15, 0)
            t_closing_end = time(15, 30)

            predicted_regime: MarketRegime | None = None

            if t_open_start <= ist_time < t_open_end:
                session_type = TradingSession.OPENING
            elif t_open_end <= ist_time < t_morning_end:
                session_type = TradingSession.MORNING_TREND
            elif t_morning_end <= ist_time < t_mid_end:
                session_type = TradingSession.MID_SESSION
            elif t_mid_end <= ist_time < t_lunch_end:
                session_type = TradingSession.LUNCH
                predicted_regime = MarketRegime.LUNCH_SESSION
            elif t_lunch_end <= ist_time < t_afternoon_end:
                session_type = TradingSession.AFTERNOON
            elif t_afternoon_end <= ist_time < t_closing_end:
                session_type = TradingSession.CLOSING
                predicted_regime = MarketRegime.CLOSING_SESSION
            else:
                session_type = TradingSession.POST_MARKET

            # Expiry day dominates session type if active and within trading hours
            if is_expiry and t_open_start <= ist_time < t_closing_end:
                predicted_regime = MarketRegime.EXPIRY_DAY

            info = SessionInfo(
                session_type=session_type,
                is_expiry_day=is_expiry,
                timestamp=ist_dt,
            )

            return info, predicted_regime

        except Exception as exc:
            raise ClassificationException(f"SessionClassifier failed: {exc}") from exc
