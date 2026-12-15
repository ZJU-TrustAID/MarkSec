"""Local Hugging Face snapshots for MarkSec.

Only ``resolve_model_path`` may download. Call it from a real model-loading
path; status, validation, local-model listing, and preset replay stay offline.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

DEFAULT_HF_ENDPOINT = "https://hf-mirror.com"
_REPO_PART = re.compile(r"[\w.-]+")


def use_default_hf_endpoint() -> None:
    """Set the mirror before importing transformers or huggingface_hub."""
    os.environ["HF_ENDPOINT"] = os.environ.get("HF_ENDPOINT") or DEFAULT_HF_ENDPOINT


def package_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_models_root(root: Path | None = None) -> Path:
    """Use an explicit model root, then the integrated repository, then this package."""
    override = os.environ.get("TRUSTLLM_MODELS_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    configured = os.environ.get("HF_MODELS_ROOT", "").strip()
    if root is None and configured:
        return Path(configured).expanduser()
    root = Path(root) if root is not None else package_root()
    return (root.parent if (root.parent / "hub").is_dir() else root) / "models"


def repo_parts(repo_id: str) -> list[str] | None:
    parts = str(repo_id or "").strip().split("/")
    if len(parts) != 2 or any(not _REPO_PART.fullmatch(part) or part in {".", ".."} for part in parts):
        return None
    return parts


def local_model_directory(
    repo_id: str, revision: str | None = None, *, models_root: Path | None = None,
) -> Path:
    parts = repo_parts(repo_id)
    if parts is None:
        raise ValueError(f"Invalid Hugging Face model ID: {repo_id!r}")
    root = Path(models_root) if models_root is not None else default_models_root()
    target = root.joinpath(*parts)
    revision = revision or "main"
    if revision != "main":
        slug = re.sub(r"[^A-Za-z0-9_.-]", "-", revision)[:40].strip(".-") or "revision"
        suffix = hashlib.sha256(revision.encode("utf-8")).hexdigest()[:8]
        target /= f"revision-{slug}-{suffix}"
    return target.resolve()


def _present(directory: Path, name: str) -> bool:
    path = directory / name
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _read_object(directory: Path, name: str) -> dict[str, Any] | None:
    try:
        value = json.loads((directory / name).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return value if isinstance(value, dict) and value else None


def _has_weight_format(directory: Path, filename: str) -> bool:
    if _present(directory, filename):
        return True
    index_name = f"{filename}.index.json"
    if not _present(directory, index_name):
        return False
    index = _read_object(directory, index_name)
    mapping = index.get("weight_map") if index else None
    if not isinstance(mapping, dict) or not mapping:
        return False
    for shard in set(mapping.values()):
        if not isinstance(shard, str) or not shard:
            return False
        shard_path = Path(shard)
        if shard_path.is_absolute() or ".." in shard_path.parts or not _present(directory, shard):
            return False
    return True


def is_complete(directory: Path) -> bool:
    """Check required config, tokenizer vocabulary, and all weight shards."""
    directory = Path(directory)
    if not _read_object(directory, "config.json") or not _read_object(directory, "tokenizer_config.json"):
        return False
    tokenizer_json = directory / "tokenizer.json"
    if tokenizer_json.exists():
        if not _read_object(directory, "tokenizer.json"):
            return False
    elif not (
        _present(directory, "tokenizer.model")
        or _present(directory, "spiece.model")
        or _present(directory, "vocab.txt")
        or (_present(directory, "vocab.json") and _present(directory, "merges.txt"))
    ):
        return False
    return _has_weight_format(directory, "model.safetensors") or _has_weight_format(directory, "pytorch_model.bin")


def has_safetensors(directory: Path) -> bool:
    return _has_weight_format(Path(directory), "model.safetensors")


def local_snapshot(
    repo_id: str, revision: str | None = None, *, models_root: Path | None = None,
) -> Path | None:
    parts = repo_parts(repo_id)
    if parts is None:
        return None
    root = Path(models_root) if models_root is not None else default_models_root()
    revision = revision or "main"
    candidates = [local_model_directory(repo_id, revision, models_root=root)]
    if revision == "main":
        candidates.append(root / parts[1])
    for candidate in candidates:
        if is_complete(candidate):
            return candidate.resolve()
    return None


def snapshot_status(
    repo_id: str, revision: str | None = None, *, models_root: Path | None = None,
) -> dict[str, Any]:
    repo_id = str(repo_id or "").strip()
    status: dict[str, Any] = {"repo": repo_id, "local": False}
    if repo_parts(repo_id) is None:
        return status
    revision = revision or "main"
    found = local_snapshot(repo_id, revision, models_root=models_root)
    if found is not None:
        status.update(local=True, path=str(found))
    else:
        status["target"] = str(local_model_directory(repo_id, revision, models_root=models_root))
    return status


def local_models(models_root: Path | None = None) -> list[dict[str, str]]:
    """List complete flat, nested, and revision snapshots for the local model picker."""
    root = Path(models_root) if models_root is not None else default_models_root()
    if not root.is_dir():
        return []
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    try:
        orgs = sorted(root.iterdir())
    except OSError:
        return found
    for child in orgs:
        if child.name.startswith(".") or not child.is_dir():
            continue
        if is_complete(child):
            entry = {"name": child.name, "path": str(child.resolve())}
            if entry["path"] not in seen:
                found.append(entry)
                seen.add(entry["path"])
            continue
        try:
            models = sorted(child.iterdir())
        except OSError:
            continue
        for model in models:
            if model.name.startswith(".") or not model.is_dir():
                continue
            if is_complete(model):
                entry = {"name": f"{child.name}/{model.name}", "path": str(model.resolve())}
                if entry["path"] not in seen:
                    found.append(entry)
                    seen.add(entry["path"])
            try:
                revisions = sorted(model.glob("revision-*"))
            except OSError:
                revisions = []
            for revision_dir in revisions:
                if revision_dir.is_dir() and is_complete(revision_dir):
                    entry = {
                        "name": f"{child.name}/{model.name} ({revision_dir.name})",
                        "path": str(revision_dir.resolve()),
                    }
                    if entry["path"] not in seen:
                        found.append(entry)
                        seen.add(entry["path"])
    return found


def _directory_size(directory: Path) -> int:
    try:
        return sum(path.stat().st_size for path in directory.rglob("*") if path.is_file())
    except OSError:
        return 0


def _repository_size(repo_id: str, revision: str) -> int | None:
    """Return the Hub file total, or None when metadata is unavailable."""
    try:
        from huggingface_hub import HfApi

        info = HfApi().model_info(repo_id, revision=revision, files_metadata=True)
        return sum(int(getattr(item, "size", 0) or 0) for item in (info.siblings or []))
    except Exception:
        return None


def _report(progress: Callable[..., None] | None, stage: str, **info: Any) -> None:
    if progress is not None:
        with contextlib.suppress(Exception):
            progress(stage, **info)


def _download_with_progress(
    repo_id: str, revision: str, target: Path, progress: Callable[..., None] | None,
    *, endpoint: str, workers: int, token: str | None,
) -> None:
    """Download in a worker thread while reporting the target directory size."""
    from marksec.util.hf_download import download_repo_snapshot

    failure: dict[str, Exception] = {}
    sizes: dict[str, int | None] = {}

    def download() -> None:
        try:
            download_repo_snapshot(
                repo_id=repo_id, target_dir=target, endpoint=endpoint,
                max_workers=workers, token=token,
            )
        except Exception as exc:
            failure["error"] = exc

    def measure_total() -> None:
        sizes["total"] = _repository_size(repo_id, revision)

    threading.Thread(target=measure_total, daemon=True).start()
    thread = threading.Thread(target=download, daemon=True)
    thread.start()
    last_report = 0.0
    while thread.is_alive():
        thread.join(0.5)
        if thread.is_alive() and time.monotonic() - last_report >= 1.0:
            last_report = time.monotonic()
            _report(
                progress, "download", received=_directory_size(target),
                total=sizes.get("total"), target=target,
            )
    if "error" in failure:
        raise failure["error"]


def resolve_model_path(
    name_or_path: str,
    revision: str | None = None,
    *,
    models_root: Path | None = None,
    log: Callable[[str], None] | None = None,
    progress: Callable[..., None] | None = None,
) -> str:
    """Use an existing local path/snapshot, otherwise download a valid HF repo ID."""
    raw = str(name_or_path or "").strip()
    if not raw:
        return raw
    candidate = Path(raw).expanduser()
    if candidate.is_absolute() or candidate.exists() or raw.startswith(("./", "../", "~/", "models/")):
        return str(candidate.resolve()) if candidate.exists() or candidate.is_absolute() else raw
    parts = repo_parts(raw)
    if parts is None:
        return raw

    revision = revision or "main"
    found = local_snapshot(raw, revision, models_root=models_root)

    def write_log(message: str) -> None:
        if log is not None:
            log(message)
        else:
            print(message, file=sys.stderr, flush=True)

    if found is not None:
        write_log(f"Using local snapshot of {raw} ({revision}): {found}")
        _report(progress, "local", path=str(found))
        return str(found)

    target = local_model_directory(raw, revision, models_root=models_root)
    write_log(f"Downloading {raw} ({revision}) to {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    endpoint = os.environ.get("HF_ENDPOINT") or DEFAULT_HF_ENDPOINT
    try:
        workers = max(1, min(16, int(os.environ.get("MARKSEC_HF_MAX_WORKERS", "4"))))
    except ValueError:
        workers = 4
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    _download_with_progress(
        raw, revision, target, progress, endpoint=endpoint, workers=workers, token=token,
    )
    if not is_complete(target):
        raise RuntimeError(f"Downloaded model snapshot is incomplete: {target}")
    _report(progress, "downloaded", received=_directory_size(target), target=target)
    return str(target)
