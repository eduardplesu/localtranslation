import os
import shutil
import uuid
from pathlib import Path


def get_app_data_dir() -> Path:
    """Root data directory (mounted volume when running in Docker)."""
    root = os.getenv("APP_DATA_DIR", str(Path(__file__).resolve().parents[2] / ".data"))
    p = Path(root)
    p.mkdir(parents=True, exist_ok=True)
    return p


def new_session_id() -> str:
    return uuid.uuid4().hex


def get_sessions_root() -> Path:
    root = get_app_data_dir() / "tmp"
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_session_dir(session_id: str) -> Path:
    d = get_sessions_root() / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def clear_session_dir(session_id: str) -> None:
    d = get_sessions_root() / session_id
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)


def clear_all_sessions() -> None:
    root = get_sessions_root()
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
