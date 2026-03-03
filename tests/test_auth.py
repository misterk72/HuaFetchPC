from huafetchpc.auth import AuthError, authenticate_interactive


def test_authenticate_interactive_missing_credentials(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    inputs = iter(["", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda _: "")

    try:
        authenticate_interactive(timeout=10, country_code="US", verbose=False)
        raised = False
    except AuthError:
        raised = True

    assert raised
