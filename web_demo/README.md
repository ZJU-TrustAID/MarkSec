# MarkSec workbench entry point

From the repository root, run `python -m web_demo.server --host 127.0.0.1 --port 8000` for standalone use. Hub launches the same entry point with `--config <rendered.json>`. The FastAPI app and static workbench are in `marksec/api/`. The installed `marksec-api` command is also supported.
