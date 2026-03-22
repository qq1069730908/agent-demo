from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_engine(
    settings.database_url,
    echo=False,
    future=True,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _sqlite_type_sql(db_engine, column) -> str:
    return column.type.compile(dialect=db_engine.dialect)


def _sqlite_default_sql(column) -> str | None:
    default = getattr(column, 'default', None)
    if default is None or getattr(default, 'is_callable', False):
        return None

    value = getattr(default, 'arg', None)
    if callable(value) or value is None:
        return None
    if isinstance(value, bool):
        return '1' if value else '0'
    if isinstance(value, (int, float)):
        return str(value)
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def sync_sqlite_schema(db_engine, metadata) -> None:
    if db_engine.dialect.name != 'sqlite':
        return

    inspector = inspect(db_engine)
    table_names = set(inspector.get_table_names())
    with db_engine.begin() as connection:
        for table in metadata.sorted_tables:
            if table.name not in table_names:
                continue

            existing_columns = {column['name'] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing_columns:
                    continue

                column_sql = f'"{column.name}" {_sqlite_type_sql(db_engine, column)}'
                default_sql = _sqlite_default_sql(column)
                if default_sql is not None:
                    column_sql += f' DEFAULT {default_sql}'

                connection.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN {column_sql}'))


def init_db() -> None:
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    sync_sqlite_schema(engine, Base.metadata)
