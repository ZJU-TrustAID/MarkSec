# Changelog

## Unreleased

- Add optional worker residency with a fixed unload countdown and a manual release button. The default 0 releases the worker after each real request; stopping a request or shutting down the service also releases it.
- Reuse complete HuggingFace snapshots from `models/<org>/<name>` before downloading on a real model load; add read-only local model and resolution endpoints.
- Add the idle-release duration setting and local-snapshot hint to the MarkSec environment card.
- Align Hub configuration copying on first open, reset, and service restart; expose `started_at` from the health endpoint while preserving the current card styling.
- Close worker stdin immediately after dispatch in the default release mode, include interface language in the worker fingerprint, and keep workers in the Hub service process group.
- Add bilingual idle-release errors, a default HuggingFace mirror, and model-download progress in the existing status area.

- Add zh/en switching for the MarkSec workbench, environment card, recorded replays, examples, presets, and detection explanations.
- Add English chapter metadata for the TrustLLM Hub.
- Fill missing English recorded replay combinations.

## [1.0.3] - 2026-12-15

- Move the implementation to the marksec namespace, retain legacy src import compatibility, and add the web_demo entry point.
- Improve installation and usage guides; fix the Hub 512-token limit and LLMP and SIRA attention masks.
- Preserve the standalone repository update and version-check workflow.

## [1.0.2] - 2026-12-14

- 测试一键更新

## [1.0.1] - 2026-12-14

- Report environment creation, package installation and validation to the Hub progress panel.

## 1.0.0 (2026-12-13)

- Unify the version at `1.0.0`: `pyproject.toml` and the API title now match `chapter.yaml` and `versions.json`.
- Wire the built-in workbench to the standalone repository update: add `scripts/one_click_update.py` and the repository-root `versions.json`, resolve the updater from the repository root in `/api/update`, and point the CHANGELOG and Releases links at this repository. Version checks go only through the TrustLLM website and report a failed check when it is unreachable.
