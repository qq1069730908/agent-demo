import asyncio
import os
import shutil
import sys
import time
from pathlib import Path

import httpx
import pytest
from sqlalchemy.orm import close_all_sessions

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

TEST_DB_PATH = ROOT / 'test.db'
os.environ.setdefault('DATABASE_URL', f"sqlite:///{TEST_DB_PATH.as_posix()}")
os.environ.setdefault('STORAGE_DIR', str(ROOT / 'test-storage'))
os.environ.setdefault('RUN_INLINE_TASKS', 'true')
os.environ.setdefault('SECRET_KEY', 'test-secret-key')
os.environ.setdefault('RAG_INDEX_DIR', str(ROOT / 'test-rag-index'))
os.environ.setdefault('RAG_CASE_LIBRARY_DIR', str(ROOT / 'test-case-library'))
os.environ.setdefault('RAG_ENABLED', 'true')

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import engine, init_db
from app.main import app




def _unlink_with_retry(path: Path) -> None:
    for _ in range(80):
        if not path.exists():
            return
        try:
            path.unlink()
            return
        except PermissionError:
            close_all_sessions()
            engine.dispose()
            time.sleep(0.05)
    if path.exists():
        path.unlink()


def _rmtree_with_retry(path: Path) -> None:
    for _ in range(80):
        if not path.exists():
            return
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            close_all_sessions()
            engine.dispose()
            time.sleep(0.05)
    if path.exists():
        shutil.rmtree(path)


class SyncASGIClient:
    def __init__(self, asgi_app):
        self.app = asgi_app
        self.base_url = 'http://testserver'

    async def _request_async(self, method: str, url: str, kwargs: dict):
        transport = httpx.ASGITransport(app=self.app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url=self.base_url,
            follow_redirects=True,
        ) as client:
            return await client.request(method, url, **kwargs)

    def request(self, method: str, url: str, **kwargs):
        return asyncio.run(self._request_async(method, url, kwargs))

    def get(self, url: str, **kwargs):
        return self.request('GET', url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request('POST', url, **kwargs)

    def patch(self, url: str, **kwargs):
        return self.request('PATCH', url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request('DELETE', url, **kwargs)


@pytest.fixture(autouse=True)
def reset_database():
    settings = get_settings()
    for path in [settings.storage_dir, settings.rag_index_dir, settings.rag_case_library_dir]:
        if path.exists():
            _rmtree_with_retry(path)
        path.mkdir(parents=True, exist_ok=True)

    (settings.rag_case_library_dir / 'commute-case.md').write_text(
        '# \u901a\u52e4\u7ef4\u7a33\u6848\u4f8b\n\n\u6cb9\u654f\u808c\u4e0a\u73ed\u65cf\u66f4\u5728\u610f\u6e05\u723d\u4fee\u62a4\u3001\u901a\u52e4\u540e\u6cdb\u7ea2\u51fa\u6cb9\u548c\u771f\u5b9e\u5bf9\u6bd4\u7406\u7531\u3002\n',
        encoding='utf-8',
    )

    close_all_sessions()
    engine.dispose()
    _unlink_with_retry(TEST_DB_PATH)
    init_db()
    yield
    close_all_sessions()
    engine.dispose()
    _unlink_with_retry(TEST_DB_PATH)


@pytest.fixture()
def client() -> SyncASGIClient:
    return SyncASGIClient(app)
