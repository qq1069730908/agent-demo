import sys
from contextlib import asynccontextmanager
from pathlib import Path

try:
    import python_multipart as _python_multipart
    import python_multipart.multipart as _python_multipart_multipart

    sys.modules.setdefault('multipart', _python_multipart)
    sys.modules.setdefault('multipart.multipart', _python_multipart_multipart)
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import auth, campaigns, knowledge, reports, tasks
from app.core.config import get_settings
from app.core.database import init_db


settings = get_settings()
WEB_DIR = Path(__file__).resolve().parent / 'web'


class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        return response


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

if WEB_DIR.exists():
    app.mount('/demo-assets', NoCacheStaticFiles(directory=WEB_DIR), name='demo-assets')


@app.get('/', include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url='/demo')


@app.get('/demo', include_in_schema=False)
def demo() -> FileResponse:
    return FileResponse(WEB_DIR / 'index.html', headers={'Cache-Control': 'no-store, no-cache, must-revalidate'})


@app.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


app.include_router(auth.router)
app.include_router(campaigns.router)
app.include_router(knowledge.router)
app.include_router(knowledge.folder_router)
app.include_router(knowledge.document_router)
app.include_router(tasks.router)
app.include_router(reports.router)