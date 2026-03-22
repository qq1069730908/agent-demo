import asyncio
import os
import shutil
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

os.environ.setdefault('DATABASE_URL', f"sqlite:///{(ROOT / 'test.db').as_posix()}")
os.environ.setdefault('STORAGE_DIR', str(ROOT / 'test-storage'))
os.environ.setdefault('RUN_INLINE_TASKS', 'true')
os.environ.setdefault('SECRET_KEY', 'test-secret-key')
os.environ.setdefault('RAG_INDEX_DIR', str(ROOT / 'test-rag-index'))
os.environ.setdefault('RAG_CASE_LIBRARY_DIR', str(ROOT / 'test-case-library'))
os.environ.setdefault('RAG_ENABLED', 'true')

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import Base, engine, init_db
from app.main import app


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
            shutil.rmtree(path)
        path.mkdir(parents=True, exist_ok=True)

    (settings.rag_case_library_dir / 'commute-case.md').write_text(
        '# 通勤维稳案例\n\n油敏肌上班族更在意清爽修护、通勤后泛红出油和真实对比理由。\n',
        encoding='utf-8',
    )

    Base.metadata.drop_all(bind=engine)
    init_db()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> SyncASGIClient:
    return SyncASGIClient(app)