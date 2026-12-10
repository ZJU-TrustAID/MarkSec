from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_MESSAGE_DIR = Path(__file__).resolve().parent / 'messages'


@lru_cache(maxsize=2)
def _catalog(language: str) -> dict[str, str]:
    try:
        data = json.loads((_MESSAGE_DIR / f'{language}.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError):
        return {}
    return data if isinstance(data, dict) else {}


def message(language: str, key: str) -> str:
    language = language if language in {'zh', 'en'} else 'zh'
    return _catalog(language).get(key) or _catalog('en').get(key) or key
