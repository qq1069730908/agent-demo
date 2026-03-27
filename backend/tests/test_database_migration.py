import sqlite3
import shutil
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from app.core.database import init_db
from app.core.migrations import upgrade_database


MIGRATION_HEAD = '20260323_0003'


def test_bootstrap_migration_reconciles_legacy_sqlite_schema():
    workspace = Path('backend/tests/.tmp-migration')
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)

    db_path = workspace / 'legacy.db'
    connection = sqlite3.connect(db_path)
    connection.execute(
        """
        CREATE TABLE knowledge_documents (
            id TEXT PRIMARY KEY,
            knowledge_base_id TEXT,
            campaign_id TEXT,
            asset_id TEXT,
            source_id TEXT,
            source_label TEXT,
            source_type TEXT,
            mime_type TEXT,
            version INTEGER,
            content_hash TEXT,
            parsing_status TEXT,
            chunk_count INTEGER,
            is_active BOOLEAN,
            created_at TEXT,
            updated_at TEXT
        )
        """
    )
    connection.commit()
    connection.close()

    upgrade_database(f"sqlite:///{db_path.as_posix()}")

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        inspector = inspect(engine)
        columns = {item['name'] for item in inspector.get_columns('knowledge_documents')}
        assert 'folder_id' in columns

        task_columns = {item['name'] for item in inspector.get_columns('generation_tasks')}
        assert {'task_type', 'target_type', 'target_id', 'payload', 'result_payload', 'attempt_count', 'max_attempts', 'timeout_seconds', 'available_at', 'heartbeat_at', 'lease_expires_at'} <= task_columns

        feedback_columns = {item['name'] for item in inspector.get_columns('report_feedback')}
        assert {'adopted', 'title_usable', 'selected_note_card_key', 'needs_rewrite'} <= feedback_columns
        assert 'alembic_version' in inspector.get_table_names()

        with engine.connect() as conn:
            version = conn.execute(text('SELECT version_num FROM alembic_version')).scalar_one()
        assert version == MIGRATION_HEAD
    finally:
        engine.dispose()


def test_init_db_creates_alembic_version_table():
    init_db()
    engine = create_engine('sqlite:///backend/test.db', future=True)
    try:
        inspector = inspect(engine)
        assert 'alembic_version' in inspector.get_table_names()
    finally:
        engine.dispose()
