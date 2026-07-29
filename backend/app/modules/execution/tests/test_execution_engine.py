"""Comprehensive tests for the Trade Execution Engine."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, time, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.broker.domain.entities import OrderResponse, OrderStatus
from backend.app.modules.execution.cache.execution_cache import ExecutionCache
from backend.app.modules.execution.domain.entities import (
    ExecutionHistoryItem,
    ExecutionLock,
    ExecutionSession,
    ExecutionStatus,
    Order,
    OrderFill,
)
from backend.app.modules.execution.domain.exceptions import (
    DuplicateExecutionException,
    ExecutionException,
    InvalidTransitionException,
)
from backend.app.modules.execution.execution_manager.manager import ExecutionManager
from backend.app.modules.execution.health.health_service import HealthService
from backend.app.modules.execution.order_manager.manager import OrderManager
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.services.execution_publisher import ExecutionPublisher
from backend.app.modules.execution.services.execution_queue import ExecutionQueue
from backend.app.modules.execution.services.order_audit_service import OrderAuditService
from backend.app.modules.execution.services.order_state_machine import OrderStateMachine
from backend.app.modules.execution.services.replay_processor import ReplayProcessor
from backend.app.modules.execution.services.workflow_lock_manager import WorkflowLockManager
from backend.app.modules.execution.synchronization.sync_service import BrokerSynchronizationService
from backend.app.modules.execution.validators.order_validator import OrderValidator
from backend.app.shared.events.market import MarketClosed


# ---------------------------------------------------------------------------
# Test State Machine
# ---------------------------------------------------------------------------


def test_order_state_machine_valid_transitions() -> None:
    # CREATED -> VALIDATED is valid
    OrderStateMachine.validate_transition(ExecutionStatus.CREATED, ExecutionStatus.VALIDATED)
    # VALIDATED -> SUBMITTED is valid
    OrderStateMachine.validate_transition(ExecutionStatus.VALIDATED, ExecutionStatus.SUBMITTED)
    # SUBMITTED -> PENDING is valid
    OrderStateMachine.validate_transition(ExecutionStatus.SUBMITTED, ExecutionStatus.PENDING)
    # PENDING -> FILLED is valid
    OrderStateMachine.validate_transition(ExecutionStatus.PENDING, ExecutionStatus.FILLED)


def test_order_state_machine_invalid_transitions() -> None:
    with pytest.raises(InvalidTransitionException):
        # FILLED -> PENDING is invalid (FILLED is terminal)
        OrderStateMachine.validate_transition(ExecutionStatus.FILLED, ExecutionStatus.PENDING)

    with pytest.raises(InvalidTransitionException):
        # CREATED -> FILLED is invalid (must validate and submit first)
        OrderStateMachine.validate_transition(ExecutionStatus.CREATED, ExecutionStatus.FILLED)


def test_order_state_machine_terminal_check() -> None:
    assert OrderStateMachine.is_terminal(ExecutionStatus.FILLED) is True
    assert OrderStateMachine.is_terminal(ExecutionStatus.FAILED) is True
    assert OrderStateMachine.is_terminal(ExecutionStatus.PENDING) is False


# ---------------------------------------------------------------------------
# Test Order Validator
# ---------------------------------------------------------------------------


def test_order_validator_success() -> None:
    validator = OrderValidator()
    # Should not raise any exception
    validator.validate_order(
        symbol="NIFTY24500CE",
        quantity=50,
        price=100.0,
        trigger_price=None,
        available_funds=10000.0,
        has_active_position=False,
        broker_connected=True,
        check_market_hours=False,
    )


def test_order_validator_insufficient_funds() -> None:
    validator = OrderValidator()
    with pytest.raises(ExecutionException, match="Insufficient funds"):
        validator.validate_order(
            symbol="NIFTY24500CE",
            quantity=100,
            price=150.0,
            trigger_price=None,
            available_funds=5000.0,  # Required 15000
            has_active_position=False,
            broker_connected=True,
            check_market_hours=False,
        )


def test_order_validator_active_position() -> None:
    validator = OrderValidator()
    with pytest.raises(ExecutionException, match="Single Active Position Rule violated"):
        validator.validate_order(
            symbol="NIFTY24500CE",
            quantity=50,
            price=100.0,
            trigger_price=None,
            available_funds=10000.0,
            has_active_position=True,
            broker_connected=True,
            check_market_hours=False,
        )


def test_order_validator_broker_disconnected() -> None:
    validator = OrderValidator()
    with pytest.raises(ExecutionException, match="disconnected"):
        validator.validate_order(
            symbol="NIFTY24500CE",
            quantity=50,
            price=100.0,
            trigger_price=None,
            available_funds=10000.0,
            has_active_position=False,
            broker_connected=False,
            check_market_hours=False,
        )


# ---------------------------------------------------------------------------
# Test Lock Manager
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_lock_manager_acquire_and_release() -> None:
    cache = AsyncMock(spec=ExecutionCache)
    repo = AsyncMock(spec=ExecutionRepository)

    # Mock successful Redis lock and DB lock acquisition
    cache.cache_lock = AsyncMock(return_value=True)
    repo.acquire_lock = AsyncMock(return_value=True)

    lock_manager = WorkflowLockManager(cache, repo)
    correlation_id = uuid4()
    execution_id = uuid4()

    # Should not raise exception
    await lock_manager.acquire_lock(correlation_id, execution_id)
    cache.cache_lock.assert_called_once()
    repo.acquire_lock.assert_called_once()

    # Test release
    cache.release_lock = AsyncMock()
    repo.release_lock = AsyncMock()
    await lock_manager.release_lock(correlation_id)
    cache.release_lock.assert_called_once_with(correlation_id)
    repo.release_lock.assert_called_once_with(correlation_id)


@pytest.mark.asyncio
async def test_workflow_lock_manager_duplicate() -> None:
    cache = AsyncMock(spec=ExecutionCache)
    repo = AsyncMock(spec=ExecutionRepository)

    # Redis returns lock already held (False)
    cache.cache_lock = AsyncMock(return_value=False)

    lock_manager = WorkflowLockManager(cache, repo)
    correlation_id = uuid4()
    execution_id = uuid4()

    with pytest.raises(DuplicateExecutionException):
        await lock_manager.acquire_lock(correlation_id, execution_id)


# ---------------------------------------------------------------------------
# Test Order Manager
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_order_manager_process_fill() -> None:
    repo = AsyncMock(spec=ExecutionRepository)
    broker = AsyncMock()

    order_id = uuid4()
    correlation_id = uuid4()
    mock_order = Order(
        order_id=order_id,
        correlation_id=correlation_id,
        symbol="NIFTY24500CE",
        direction="BUY",
        order_type="MARKET",
        broker_order_id="B-001",
        status="PENDING",
        quantity=100,
        price=120.0,
    )
    repo.get_order_by_broker_id = AsyncMock(return_value=mock_order)
    repo.save_fill = AsyncMock()
    repo.get_fills_for_order = AsyncMock(
        return_value=[
            OrderFill(
                order_id=order_id,
                execution_id=correlation_id,
                broker_order_id="B-001",
                fill_price=122.0,
                fill_quantity=40,
            ),
            OrderFill(
                order_id=order_id,
                execution_id=correlation_id,
                broker_order_id="B-001",
                fill_price=118.0,
                fill_quantity=60,
            ),
        ]
    )
    repo.save_order = AsyncMock()

    mgr = OrderManager(repo, broker)
    updated = await mgr.process_fill("B-001", 118.0, 60)

    # Average price = (122.0 * 40 + 118.0 * 60) / 100 = 119.6
    assert updated.status == "FILLED"
    assert updated.filled_quantity == 100
    assert updated.filled_price == 119.6
    repo.save_fill.assert_called_once()
    repo.save_order.assert_called_once()


# ---------------------------------------------------------------------------
# Test Execution Manager
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_execution_manager_success() -> None:
    settings = MagicMock(spec=Settings)
    settings.is_live_trading = False
    settings.allows_broker_orders = True
    settings.account_balance = 100000.0
    repo = AsyncMock(spec=ExecutionRepository)
    cache = AsyncMock(spec=ExecutionCache)
    lock_manager = AsyncMock(spec=WorkflowLockManager)
    validator = MagicMock(spec=OrderValidator)
    order_manager = AsyncMock(spec=OrderManager)
    publisher = AsyncMock(spec=ExecutionPublisher)
    audit = AsyncMock(spec=OrderAuditService)
    queue = MagicMock(spec=ExecutionQueue)

    queue.register = MagicMock(return_value=True)
    lock_manager.acquire_lock = AsyncMock()
    repo.save_session = AsyncMock()
    cache.cache_session = AsyncMock()
    validator.validate_order = MagicMock()

    # Mock order placement filled immediately
    mock_order = Order(
        correlation_id=uuid4(),
        symbol="NIFTY24500CE",
        direction="BUY",
        order_type="MARKET",
        broker_order_id="MOCK-1",
        status="FILLED",
        quantity=50,
        price=100.0,
        filled_price=100.0,
    )
    order_manager.submit_order = AsyncMock(return_value=mock_order)

    exec_mgr = ExecutionManager(
        settings, repo, cache, lock_manager, validator, order_manager, publisher, audit, queue
    )

    session = await exec_mgr.execute_trade(
        trade_id=uuid4(),
        correlation_id=uuid4(),
        symbol="NIFTY24500CE",
        direction="BUY",
        quantity=50,
        order_type="MARKET",
        price=100.0,
        check_market_hours=False,
    )

    assert session.status == ExecutionStatus.FILLED
    publisher.publish_started.assert_called_once()
    publisher.publish_filled.assert_called_once()
    publisher.publish_completed.assert_called_once()


@pytest.mark.asyncio
async def test_execution_manager_transient_failure_retry() -> None:
    settings = MagicMock(spec=Settings)
    settings.is_live_trading = False
    settings.allows_broker_orders = True
    settings.account_balance = 100000.0
    repo = AsyncMock(spec=ExecutionRepository)
    cache = AsyncMock(spec=ExecutionCache)
    lock_manager = AsyncMock(spec=WorkflowLockManager)
    validator = MagicMock(spec=OrderValidator)
    order_manager = AsyncMock(spec=OrderManager)
    publisher = AsyncMock(spec=ExecutionPublisher)
    audit = AsyncMock(spec=OrderAuditService)
    queue = MagicMock(spec=ExecutionQueue)

    queue.register = MagicMock(return_value=True)
    lock_manager.acquire_lock = AsyncMock()
    validator.validate_order = MagicMock()

    # First call throws network connection error (transient); second call succeeds
    order_manager.submit_order = AsyncMock(
        side_effect=[
            ExecutionException("Temporary network timeout connection error 503"),
            Order(
                correlation_id=uuid4(),
                symbol="NIFTY24500CE",
                direction="BUY",
                order_type="MARKET",
                broker_order_id="MOCK-2",
                status="FILLED",
                quantity=50,
                price=100.0,
                filled_price=100.0,
            ),
        ]
    )

    exec_mgr = ExecutionManager(
        settings, repo, cache, lock_manager, validator, order_manager, publisher, audit, queue
    )

    # Patch asyncio.sleep to avoid delays in tests
    with MagicMock():
        session = await exec_mgr.execute_trade(
            trade_id=uuid4(),
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            direction="BUY",
            quantity=50,
            order_type="MARKET",
            price=100.0,
            check_market_hours=False,
        )

    assert session.status == ExecutionStatus.FILLED
    assert order_manager.submit_order.call_count == 2


# ---------------------------------------------------------------------------
# Test Replay Processor
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_replay_processor() -> None:
    repo = AsyncMock(spec=ExecutionRepository)
    execution_id = uuid4()
    correlation_id = uuid4()

    repo.get_history = AsyncMock(
        return_value=[
            ExecutionHistoryItem(
                execution_id=execution_id,
                correlation_id=correlation_id,
                old_status="CREATED",
                new_status="VALIDATED",
            ),
            ExecutionHistoryItem(
                execution_id=execution_id,
                correlation_id=correlation_id,
                old_status="VALIDATED",
                new_status="SUBMITTED",
            ),
            ExecutionHistoryItem(
                execution_id=execution_id,
                correlation_id=correlation_id,
                old_status="SUBMITTED",
                new_status="FILLED",
            ),
        ]
    )

    replay = ReplayProcessor(repo)
    path = await replay.replay_session(execution_id)
    assert path == ["CREATED", "VALIDATED", "SUBMITTED", "FILLED"]
