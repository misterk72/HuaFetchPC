"""Authentication helpers (Zepp via huami_token)."""

from __future__ import annotations

import getpass

from . import config
from .models import SessionToken


class AuthError(RuntimeError):
    """Authentication failure."""


def authenticate_interactive(
    *,
    timeout: float,
    country_code: str,
    verbose: bool,
) -> SessionToken:
    del timeout  # huami_token handles its own request timeouts.
    del country_code  # huami_token's Zepp flow currently uses built-in values.

    try:
        from huami_token.errors import HuamiTokenError
        from huami_token.zepp import ZeppSession
    except ModuleNotFoundError as exc:
        raise AuthError(
            "Missing dependency 'huami-token'. Install project deps: pip install -e ."
        ) from exc

    username = input("Zepp email/phone: ").strip()
    password = getpass.getpass("Zepp password: ").strip()
    if not username or not password:
        raise AuthError("Missing Zepp credentials")

    try:
        session = ZeppSession(username=username, password=password)
        session.login()
    except HuamiTokenError as exc:
        raise AuthError(f"Zepp authentication failed: {exc}") from exc

    if verbose:
        print("[auth] Zepp login successful")

    return SessionToken(
        login_token=session.login_token,
        app_token=session.app_token,
        user_id=session.user_id,
    )
