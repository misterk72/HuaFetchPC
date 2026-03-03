from types import SimpleNamespace

from huafetchpc import api, auth, cli
from huafetchpc.models import SessionToken


def test_auth_backend_fallback(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls = []

    def fake_http_json_request(*, url, method, timeout):  # type: ignore[no-untyped-def]
        calls.append(url)
        if "account-us2.huami.com" in url:
            raise auth.AuthError("first backend failed")
        return {
            "token_info": {
                "login_token": "l",
                "app_token": "a",
                "user_id": "u",
            }
        }

    monkeypatch.setattr(auth, "_http_json_request", fake_http_json_request)

    session = auth.exchange_request_code(request_code="abc", country_code="CN", timeout=5, verbose=False)

    assert session.user_id == "u"
    assert any("account-us2.huami.com" in call for call in calls)
    assert any("account.huami.com" in call for call in calls)


def test_cli_uses_cache_without_interactive_login(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    cache_file = tmp_path / "session.json"
    cache_file.write_text('{"login_token":"l","app_token":"a","user_id":"u"}', encoding="utf-8")

    def fake_fetch_wearables(*, session, timeout, verbose=False):  # type: ignore[no-untyped-def]
        return []

    def should_not_be_called(**kwargs):  # type: ignore[no-untyped-def]
        raise AssertionError("interactive login should not be called")

    monkeypatch.setattr(api, "fetch_wearables", fake_fetch_wearables)
    monkeypatch.setattr(auth, "authenticate_interactive", should_not_be_called)

    exit_code = cli.main(["fetch", "--cache-file", str(cache_file)])

    assert exit_code == 0


def test_cli_relogin_when_cached_token_rejected(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    cache_file = tmp_path / "session.json"
    cache_file.write_text('{"login_token":"oldl","app_token":"olda","user_id":"oldu"}', encoding="utf-8")

    state = SimpleNamespace(count=0)

    def fake_fetch_wearables(*, session, timeout, verbose=False):  # type: ignore[no-untyped-def]
        state.count += 1
        if state.count == 1:
            raise api.ApiAuthError("expired")
        return []

    def fake_authenticate_interactive(**kwargs):  # type: ignore[no-untyped-def]
        return SessionToken(login_token="newl", app_token="newa", user_id="newu")

    monkeypatch.setattr(api, "fetch_wearables", fake_fetch_wearables)
    monkeypatch.setattr(auth, "authenticate_interactive", fake_authenticate_interactive)

    exit_code = cli.main(["fetch", "--cache-file", str(cache_file)])

    assert exit_code == 0
    assert state.count == 2
