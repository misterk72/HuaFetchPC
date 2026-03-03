"""Authentication helpers (Zepp via huami_token + Xiaomi fallback)."""

from __future__ import annotations

import json
import getpass
import webbrowser
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from . import config
from .models import SessionToken


class AuthError(RuntimeError):
    """Authentication failure."""


def build_authorize_url() -> str:
    params = {
        "skip_confirm": "true",
        "client_id": config.AUTHORIZE_CLIENT_ID,
        "pt": "0",
        "scope": config.AUTHORIZE_SCOPE,
        "redirect_uri": config.AUTHORIZE_REDIRECT_URI,
        "_locale": config.AUTHORIZE_LOCALE,
        "response_type": "code",
    }
    return f"https://{config.AUTHORIZE_HOST}{config.AUTHORIZE_PATH}?{urlencode(params)}"


def extract_request_code(raw: str) -> str | None:
    value = raw.strip()
    if not value:
        return None

    # Full redirected URL from Xiaomi page.
    if "://" in value:
        parsed = urlparse(value)
        query = parse_qs(parsed.query)
        code = query.get("code", [None])[0]
        if isinstance(code, str) and code:
            return code

    # User may paste just the code.
    if "code=" not in value and "&" not in value and "?" not in value:
        return value

    # User may paste raw query string with code=...
    query = parse_qs(value.lstrip("?"))
    code = query.get("code", [None])[0]
    if isinstance(code, str) and code:
        return code

    return None


def authenticate_interactive(
    *,
    timeout: float,
    country_code: str,
    port: int,
    verbose: bool,
    auth_method: str = config.DEFAULT_AUTH_METHOD,
) -> SessionToken:
    if auth_method == "zepp":
        return _authenticate_zepp_interactive(
            timeout=timeout,
            country_code=country_code,
            verbose=verbose,
        )

    if auth_method != "xiaomi":
        raise AuthError(f"Unsupported auth method: {auth_method}")

    del port  # Kept for CLI backward compatibility; not used in manual auth mode.

    auth_url = build_authorize_url()

    opened = webbrowser.open(auth_url)
    if not opened:
        print("Unable to open browser automatically. Open this URL manually:")
    print(auth_url)

    if verbose:
        print("[auth] use Xiaomi login page, then copy the final URL (or just the code) here")
        print(f"[auth] HTTP timeout configured to {timeout}s")

    for attempt in range(1, 4):
        raw = input("Paste redirected URL or code: ")
        request_code = extract_request_code(raw)
        if request_code:
            return exchange_request_code(
                request_code=request_code,
                country_code=country_code,
                timeout=timeout,
                verbose=verbose,
            )

        print(f"Invalid input (attempt {attempt}/3). Provide full URL containing ?code=... or raw code.")

    raise AuthError("Unable to extract request code from user input")


def _authenticate_zepp_interactive(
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


def exchange_request_code(
    *,
    request_code: str,
    country_code: str,
    timeout: float,
    verbose: bool,
) -> SessionToken:
    params = {
        "app_name": "com.huami.midong",
        "country_code": country_code,
        "code": request_code,
        "device_id": "00:00:00:00:00:00",
        "device_model": "android_phone",
        "app_version": "5.2.0-play",
        "grant_type": "request_token",
        "third_name": "mi-watch",
    }

    backend_errors: list[str] = []
    for authority in config.LOGIN_AUTHORITIES:
        url = f"https://{authority}{config.LOGIN_PATH}?{urlencode(params)}"
        if verbose:
            print(f"[auth] trying backend {authority}")

        try:
            payload = _http_json_request(url=url, method="POST", timeout=timeout)
            return parse_session_token_payload(payload, authority=authority)
        except Exception as exc:  # noqa: BLE001
            backend_errors.append(f"{authority}: {exc}")
            if verbose:
                print(f"[auth] backend {authority} failed: {exc}")

    if backend_errors:
        raise AuthError("Sign-in failed across all backends: " + " | ".join(backend_errors))

    raise AuthError("Sign-in failed across all backends")


def parse_session_token_payload(payload: dict[str, object], authority: str | None = None) -> SessionToken:
    error_code = payload.get("error_code")
    if isinstance(error_code, str):
        where = f" from {authority}" if authority else ""
        raise AuthError(f"Huami API error{where}: error_code={error_code}")

    token_info = payload.get("token_info")
    if not isinstance(token_info, dict):
        raise AuthError("Invalid login response: missing token_info")

    login_token = token_info.get("login_token")
    app_token = token_info.get("app_token")
    user_id = token_info.get("user_id")

    if not (isinstance(login_token, str) and isinstance(app_token, str) and isinstance(user_id, str)):
        raise AuthError("Invalid login response: incomplete token fields")

    return SessionToken(login_token=login_token, app_token=app_token, user_id=user_id)


def _http_json_request(*, url: str, method: str, timeout: float) -> dict[str, object]:
    request = Request(
        url=url,
        method=method,
        data=b"" if method.upper() == "POST" else None,
        headers={
            "Content-Type": "application/json",
            "User-Agent": config.USER_AGENT,
        },
    )

    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310
            body = response.read().decode("utf-8", errors="replace")
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise AuthError(f"HTTP {exc.code}: {body[:200]}") from exc
    except URLError as exc:
        raise AuthError(f"Network error: {exc.reason}") from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise AuthError("Invalid JSON payload returned by auth backend") from exc

    if not isinstance(parsed, dict):
        raise AuthError("Unexpected auth response type")

    return parsed
