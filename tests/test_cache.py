import os

from huafetchpc.cache import load_session, save_session
from huafetchpc.models import SessionToken


def test_cache_save_and_load(tmp_path) -> None:  # type: ignore[no-untyped-def]
    cache_file = tmp_path / "session.json"
    session = SessionToken(login_token="l", app_token="a", user_id="u")

    save_session(str(cache_file), session)
    loaded = load_session(str(cache_file))

    assert loaded is not None
    assert loaded.login_token == "l"
    assert loaded.app_token == "a"
    assert loaded.user_id == "u"

    if os.name != "nt":
        mode = cache_file.stat().st_mode & 0o777
        assert mode == 0o600
