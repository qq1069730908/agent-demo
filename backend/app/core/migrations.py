from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import get_settings


BASE_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI_PATH = BASE_DIR / 'alembic.ini'
ALEMBIC_SCRIPT_PATH = BASE_DIR / 'alembic'


def build_alembic_config(database_url: str | None = None) -> Config:
    config = Config(str(ALEMBIC_INI_PATH))
    config.set_main_option('script_location', str(ALEMBIC_SCRIPT_PATH))
    config.set_main_option('sqlalchemy.url', database_url or get_settings().database_url)
    config.attributes['configure_logger'] = False
    return config


def upgrade_database(database_url: str | None = None, revision: str = 'head') -> None:
    command.upgrade(build_alembic_config(database_url), revision)
