import uuid
from pathlib import Path

from app.core.config import get_settings


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def save_campaign_file(self, campaign_id: str, file_name: str, content: bytes) -> str:
        return self.save_bucket_file(campaign_id, file_name, content)

    def save_bucket_file(self, bucket: str, file_name: str, content: bytes) -> str:
        safe_name = Path(file_name).name or f'asset-{uuid.uuid4().hex}'
        target_dir = self.settings.storage_dir / bucket
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f'{uuid.uuid4().hex}-{safe_name}'
        target_path.write_bytes(content)
        return str(target_path)

    def delete_paths(self, paths: list[str]) -> None:
        for raw_path in paths:
            if not raw_path:
                continue
            path = Path(raw_path)
            if path.exists() and path.is_file():
                path.unlink(missing_ok=True)
            parent = path.parent
            if parent.exists() and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()