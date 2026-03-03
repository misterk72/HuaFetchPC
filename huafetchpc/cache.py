"""Local session cache handling."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import SessionToken


def _expand_cache_path(cache_file: str) -> Path:
    return Path(cache_file).expanduser()


def load_session(cache_file: str) -> SessionToken | None:
    path = _expand_cache_path(cache_file)
    if not path.exists():
        return None

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    login_token = payload.get("login_token")
    app_token = payload.get("app_token")
    user_id = payload.get("user_id")

    if not (isinstance(login_token, str) and isinstance(app_token, str) and isinstance(user_id, str)):
        return None

    return SessionToken(login_token=login_token, app_token=app_token, user_id=user_id)


def save_session(cache_file: str, session: SessionToken) -> None:
    path = _expand_cache_path(cache_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(session.to_dict(), indent=2), encoding="utf-8")
    _set_restricted_permissions(path)


def delete_session(cache_file: str) -> None:
    path = _expand_cache_path(cache_file)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _set_restricted_permissions(path: Path) -> None:
    if os.name != "nt":
        os.chmod(path, 0o600)
