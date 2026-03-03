from huafetchpc.auth import AuthError, extract_request_code, parse_session_token_payload


def test_parse_session_token_payload_success() -> None:
    payload = {
        "token_info": {
            "login_token": "login123",
            "app_token": "app123",
            "user_id": "user123",
        }
    }

    session = parse_session_token_payload(payload)

    assert session.login_token == "login123"
    assert session.app_token == "app123"
    assert session.user_id == "user123"


def test_parse_session_token_payload_invalid() -> None:
    payload = {"token_info": {"login_token": "only"}}

    try:
        parse_session_token_payload(payload)
        raised = False
    except AuthError:
        raised = True

    assert raised


def test_parse_session_token_payload_error_code() -> None:
    payload = {"error_code": "0106"}

    try:
        parse_session_token_payload(payload)
        raised = False
    except AuthError:
        raised = True

    assert raised


def test_extract_request_code_from_full_url() -> None:
    raw = "https://hm.xiaomi.com/watch.do?code=abc123&state=xyz"
    assert extract_request_code(raw) == "abc123"


def test_extract_request_code_from_raw_code() -> None:
    assert extract_request_code("abc123") == "abc123"
