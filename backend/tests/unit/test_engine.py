"""Unit tests for the database engine / migration runner."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock


class TestRunMigrations:
    def test_run_migrations_calls_alembic_upgrade(self):
        mock_cfg = MagicMock()

        with (
            patch("alembic.config.Config", return_value=mock_cfg) as MockConfig,
            patch("alembic.command.upgrade") as mock_upgrade,
        ):
            from app.db.engine import _run_migrations
            _run_migrations()

        MockConfig.assert_called_once_with("alembic.ini")
        mock_upgrade.assert_called_once_with(mock_cfg, "head")

    def test_run_migrations_sets_database_url(self):
        mock_cfg = MagicMock()
        test_url = "sqlite+aiosqlite:////tmp/test.db"

        with (
            patch("alembic.config.Config", return_value=mock_cfg),
            patch("alembic.command.upgrade"),
            patch("app.db.engine.settings") as mock_settings,
        ):
            mock_settings.database_url = test_url
            from app.db import engine as eng
            eng._run_migrations()

        mock_cfg.set_main_option.assert_called_with("sqlalchemy.url", test_url)


@pytest.mark.asyncio
async def test_init_db_creates_data_directory(tmp_path):
    """init_db should create the data directory for SQLite paths."""
    db_file = tmp_path / "subdir" / "nous.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"

    with (
        patch("app.db.engine.settings") as mock_settings,
        patch("app.db.engine._run_migrations"),
    ):
        mock_settings.database_url = db_url
        from app.db import engine as eng
        await eng.init_db()

    assert db_file.parent.exists()


@pytest.mark.asyncio
async def test_init_db_prints_confirmation(capsys):
    """init_db should print a confirmation message after applying migrations."""
    with (
        patch("app.db.engine.settings") as mock_settings,
        patch("app.db.engine._run_migrations"),
        patch("os.makedirs"),
    ):
        mock_settings.database_url = "sqlite+aiosqlite:////data/nous.db"
        from app.db import engine as eng
        await eng.init_db()

    captured = capsys.readouterr()
    assert "migrations" in captured.out.lower()
