"""Structured JSON logging configuration."""

import logging
import sys

import structlog

from backend.app.core.config.settings import Settings


def configure_logging(settings: Settings) -> None:
    """Configure JSON logging for application and request logs."""

    level = getattr(logging, settings.log_level, logging.INFO)
    logging.basicConfig(stream=sys.stdout, format="%(message)s", level=level, force=True)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )
