"""Small, explicit wrapper around the workbench's real inference engine."""

from __future__ import annotations

import gc
import json
from pathlib import Path
from typing import Any


class Report(dict):
    """A JSON-compatible result returned by MarkSec."""

    def to_dict(self) -> dict[str, Any]:
        return dict(self)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class Watermarker:
    """Generate, detect and scrub using the same implementations as the workbench.

    Models load on the first actual call. By default each call releases the
    model afterwards; set keep_model=True and call close() to reuse it.
    """

    def __init__(self, *, model: str, method: str = 'KGW', device: str = 'auto',
                 dtype: str = 'auto', seed: int = 42, revision: str = 'main',
                 keep_model: bool = False, uw_key: str | None = None):
        if method not in ('KGW', 'Unigram', 'SynthID', 'UW'):
            raise ValueError(f'Unsupported watermark method: {method}')
        if uw_key is not None and not uw_key:
            raise ValueError('uw_key must not be empty')
        self.model, self.method, self.device, self.dtype = model, method, device, dtype
        self.seed, self.revision, self.keep_model, self.uw_key = seed, revision, keep_model, uw_key
        self._engine = None

    def _get_engine(self):
        if self._engine is None:
            from marksec.api.engine import ToolkitEngine
            from marksec.api.settings import Settings, _uw_key_from_env_or_file

            key = self.uw_key
            if self.method == 'UW' and key is None:
                key = _uw_key_from_env_or_file()
            settings = Settings(model_id=self.model, model_revision=self.revision,
                                device=self.device, dtype=self.dtype, seed=self.seed,
                                uw_key=key or Settings.uw_key)
            self._engine = ToolkitEngine(settings)
        return self._engine

    def _call(self, operation: str, **kwargs) -> Report:
        try:
            return Report(getattr(self._get_engine(), operation)(**kwargs))
        finally:
            if not self.keep_model:
                self.close()

    def generate(self, prompt: str, *, max_new_tokens: int = 512, **parameters) -> Report:
        return self._call('run', prompt=prompt, watermark=self.method, attack='none',
                          max_new_tokens=max_new_tokens, seed=self.seed, **parameters)

    def detect(self, text: str, *, prompt: str | None = None, **parameters) -> Report:
        return self._call('detect', text=text, prompt=prompt, watermark=self.method, **parameters)

    def scrub(self, text: str, *, prompt: str, attack: str = 'LLMP',
              max_new_tokens: int = 512, **parameters) -> Report:
        return self._call('attack', text=text, prompt=prompt, watermark=self.method,
                          attack=attack, max_new_tokens=max_new_tokens, seed=self.seed,
                          **parameters)

    def close(self) -> None:
        engine, self._engine = self._engine, None
        if engine is not None:
            engine.model = None
            engine.tokenizer = None
            del engine
            gc.collect()
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
