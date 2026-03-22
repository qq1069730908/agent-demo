from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = 'XHS Launch Planner Agent'
    app_env: str = 'dev'
    app_host: str = '0.0.0.0'
    app_port: int = 8000
    api_prefix: str = ''
    secret_key: str = 'change-me-in-production'
    access_token_expire_minutes: int = 60 * 24 * 7

    database_url: str = Field(
        default=f"sqlite:///{(BASE_DIR / 'dev.db').as_posix()}",
        alias='DATABASE_URL',
    )
    storage_dir: Path = Field(default=BASE_DIR / 'storage', alias='STORAGE_DIR')
    local_runs_dir: Path = Field(default=BASE_DIR / 'local-runs', alias='LOCAL_RUNS_DIR')
    redis_url: str = Field(default='redis://redis:6379/0', alias='REDIS_URL')

    run_inline_tasks: bool = Field(default=False, alias='RUN_INLINE_TASKS')
    worker_poll_interval_seconds: int = Field(default=3, alias='WORKER_POLL_INTERVAL_SECONDS')

    llm_model: str = Field(default='deepseek-chat', alias='LLM_MODEL')
    llm_api_key: str | None = Field(default=None, alias='LLM_API_KEY')
    llm_base_url: str = Field(default='https://api.deepseek.com', alias='LLM_BASE_URL')

    rag_enabled: bool = Field(default=True, alias='RAG_ENABLED')
    rag_index_dir: Path = Field(default=BASE_DIR / 'rag-index', alias='RAG_INDEX_DIR')
    rag_case_library_dir: Path = Field(default=BASE_DIR / 'case-library', alias='RAG_CASE_LIBRARY_DIR')
    rag_top_k_asset: int = Field(default=4, alias='RAG_TOP_K_ASSET')
    rag_top_k_case: int = Field(default=4, alias='RAG_TOP_K_CASE')
    rag_chunk_size: int = Field(default=500, alias='RAG_CHUNK_SIZE')
    rag_chunk_overlap: int = Field(default=80, alias='RAG_CHUNK_OVERLAP')
    rag_context_char_limit: int = Field(default=4000, alias='RAG_CONTEXT_CHAR_LIMIT')

    embed_provider: str = Field(default='zhipu', alias='EMBED_PROVIDER')
    embed_base_url: str = Field(default='https://open.bigmodel.cn/api/paas/v4', alias='EMBED_BASE_URL')
    embed_api_key: str | None = Field(default=None, alias='EMBED_API_KEY')
    embed_model: str = Field(default='embedding-3', alias='EMBED_MODEL')

    enable_hotspot_search: bool = Field(default=False, alias='ENABLE_HOTSPOT_SEARCH')
    hotspot_search_url: str | None = Field(default=None, alias='HOTSPOT_SEARCH_URL')
    hotspot_search_api_key: str | None = Field(default=None, alias='HOTSPOT_SEARCH_API_KEY')

    wechat_app_id: str | None = Field(default=None, alias='WECHAT_APP_ID')
    wechat_app_secret: str | None = Field(default=None, alias='WECHAT_APP_SECRET')

    local_workspace_auth_enabled: bool = Field(default=True, alias='LOCAL_WORKSPACE_AUTH_ENABLED')
    local_workspace_openid: str = Field(default='local-workspace-owner', alias='LOCAL_WORKSPACE_OPENID')
    local_workspace_nickname: str = Field(default='本地工作区', alias='LOCAL_WORKSPACE_NICKNAME')

    cors_origins: list[str] = Field(
        default=['http://localhost:10086', 'http://127.0.0.1:10086'],
        alias='CORS_ORIGINS',
    )

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore',
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.local_runs_dir.mkdir(parents=True, exist_ok=True)
    settings.rag_index_dir.mkdir(parents=True, exist_ok=True)
    settings.rag_case_library_dir.mkdir(parents=True, exist_ok=True)
    return settings
