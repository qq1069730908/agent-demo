import sqlite3
import shutil
from pathlib import Path

from sqlalchemy import create_engine, inspect

from app.core.database import Base, sync_sqlite_schema


def test_sync_sqlite_schema_adds_missing_columns():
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

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(bind=engine)
    sync_sqlite_schema(engine, Base.metadata)

    columns = {item['name'] for item in inspect(engine).get_columns('knowledge_documents')}
    assert 'folder_id' in columns
