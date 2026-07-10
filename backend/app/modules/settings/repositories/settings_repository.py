"""Settings database repository."""

from sqlalchemy import select, update, insert

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import SettingsRecord, SettingsAuditLogRecord
from backend.app.modules.settings.domain.entities import SettingsAudit


class SettingsRepository:
    """Persistence boundary for configuration key-values and append-only audits."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_setting(self, category: str, key: str) -> dict | None:
        """Retrieve a specific setting payload."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(SettingsRecord)
                .where(SettingsRecord.category == category, SettingsRecord.key == key)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return record.value if record else None

    async def get_settings_by_category(self, category: str) -> dict[str, dict]:
        """Retrieve all configuration key-values in a category."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(SettingsRecord).where(SettingsRecord.category == category)
            )
            records = result.scalars().all()
            return {r.key: r.value for r in records}

    async def get_all_settings(self) -> dict[str, dict[str, dict]]:
        """Retrieve all settings grouped by category."""
        async with self._database_manager.session() as session:
            result = await session.execute(select(SettingsRecord))
            records = result.scalars().all()
            grouped: dict[str, dict[str, dict]] = {}
            for r in records:
                grouped.setdefault(r.category, {})
                grouped[r.category][r.key] = r.value
            return grouped

    async def save_setting(self, category: str, key: str, value: dict) -> None:
        """Upsert a configuration value in the database."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(SettingsRecord)
                .where(SettingsRecord.category == category, SettingsRecord.key == key)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            if record:
                await session.execute(
                    update(SettingsRecord)
                    .where(SettingsRecord.category == category, SettingsRecord.key == key)
                    .values(value=value)
                )
            else:
                record = SettingsRecord(category=category, key=key, value=value)
                session.add(record)
            await session.commit()

    async def save_audit_log(self, audit: SettingsAudit) -> None:
        """Write an append-only audit trail record."""
        async with self._database_manager.session() as session:
            record = SettingsAuditLogRecord(
                audit_id=audit.audit_id,
                category=audit.category,
                key=audit.key,
                old_value=audit.old_value,
                new_value=audit.new_value,
                changed_at=audit.changed_at,
            )
            session.add(record)
            await session.commit()

    async def get_audit_logs(self) -> list[SettingsAudit]:
        """Retrieve settings modifications audit history."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(SettingsAuditLogRecord).order_by(SettingsAuditLogRecord.changed_at.desc())
            )
            records = result.scalars().all()
            return [
                SettingsAudit(
                    audit_id=r.audit_id,
                    category=r.category,
                    key=r.key,
                    old_value=r.old_value,
                    new_value=r.new_value,
                    changed_at=r.changed_at,
                )
                for r in records
            ]
