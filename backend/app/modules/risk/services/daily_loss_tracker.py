"""Daily loss limit enforcement."""


class DailyLossTracker:
    """Checks whether a new trade would breach the daily loss limit."""

    def check(
        self,
        realized_pnl_today: float,
        potential_max_loss: float,
        max_daily_loss: float,
    ) -> tuple[bool, float, float, str]:
        """Check daily loss limit.

        Returns:
            (passed, daily_used, daily_remaining, message)
        """
        daily_used = abs(realized_pnl_today)
        daily_remaining = max_daily_loss - daily_used

        if daily_used + potential_max_loss > max_daily_loss:
            return (
                False,
                daily_used,
                daily_remaining,
                f"Daily loss limit would be breached. "
                f"Used={daily_used:.2f}, New risk={potential_max_loss:.2f}, "
                f"Limit={max_daily_loss:.2f}",
            )

        return True, daily_used, daily_remaining, "Daily loss limit check passed"
