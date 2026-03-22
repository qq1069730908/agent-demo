from collections.abc import Iterable

import requests

from app.core.config import get_settings


DEFAULT_HOTSPOTS = {
    '\u7f8e\u5986\u62a4\u80a4': [
        '\u6625\u590f\u6362\u5b63\u7ef4\u7a33',
        '\u6cb9\u76ae\u901a\u52e4\u62a4\u80a4',
        '\u654f\u611f\u808c\u4fee\u62a4\u7cbe\u7b80\u6d41\u7a0b',
        '\u6210\u5206\u515a\u529f\u6548\u5bf9\u6bd4',
        '\u5986\u524d\u4fdd\u6e7f\u6253\u5e95',
        '\u5b66\u751f\u515a\u9884\u7b97\u53cb\u597d\u62a4\u80a4',
    ]
}


class HotspotService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def get_hotspots(self, keywords: Iterable[str]) -> list[str]:
        base = list(DEFAULT_HOTSPOTS['\u7f8e\u5986\u62a4\u80a4'])
        query = ' '.join(keywords).strip()
        if not query:
            return base
        if not self.settings.enable_hotspot_search or not self.settings.hotspot_search_url:
            return self._merge(base, query)

        try:
            response = requests.get(
                self.settings.hotspot_search_url,
                params={'q': query},
                headers={'Authorization': f"Bearer {self.settings.hotspot_search_api_key or ''}"},
                timeout=8,
            )
            response.raise_for_status()
            data = response.json()
            items = data.get('items', [])
            remote_hotspots = [str(item.get('title', '')).strip() for item in items if item.get('title')]
            return self._merge(base + remote_hotspots, query)
        except Exception:
            return self._merge(base, query)

    def _merge(self, items: list[str], query: str) -> list[str]:
        merged: list[str] = []
        for item in [query, *items]:
            normalized = item.strip()
            if normalized and normalized not in merged:
                merged.append(normalized)
        return merged[:8]