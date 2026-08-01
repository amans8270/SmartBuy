"""Pytest configuration and mocks."""

import os
import sys

# Force safe test environment variables at the root level
os.environ["SMARTBUY_ENVIRONMENT"] = "test"
os.environ["SMARTBUY_STARTUP_CONNECT_EXTERNAL"] = "False"
os.environ["SMARTBUY_ENGINE_REQUIRE_MARKET_HOURS"] = "False"
os.environ["SMARTBUY_DATABASE_URL"] = "sqlite+aiosqlite:///test_temp.db"
os.environ["SMARTBUY_REDIS_URL"] = "redis://127.0.0.1:6379/0"
os.environ["SMARTBUY_RABBITMQ_URL"] = "amqp://guest:guest@127.0.0.1:5672/"

from unittest.mock import MagicMock

try:
    import numpy
except ImportError:
    sys.modules["numpy"] = MagicMock()

try:
    import pandas
except ImportError:
    sys.modules["pandas"] = MagicMock()

# Mock prometheus_client to avoid import errors on test envs
mock_prometheus = MagicMock()
mock_prometheus.CONTENT_TYPE_LATEST = "text/plain"
mock_prometheus.generate_latest = MagicMock(return_value=b"smartbuy_http_requests_total 1.0")
sys.modules["prometheus_client"] = mock_prometheus
