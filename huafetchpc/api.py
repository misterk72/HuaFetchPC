"""Wearables API access and mapping."""

from __future__ import annotations

import json
import secrets
import uuid
import gzip
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import config
from .models import SessionToken, Wearable


class ApiError(RuntimeError):
    """General API error."""


class ApiAuthError(ApiError):
    """Authentication/authorization failure."""


def fetch_wearables(session: SessionToken, timeout: float, verbose: bool = False) -> list[Wearable]:
    path = f"/users/{session.user_id}/devices"
    query = urlencode(
        {
            "enableMultiDevice": config.WEARABLES_ENABLE_MULTI_DEVICE,
            "enableMultiDeviceOnMultiType": "true",
            "userid": session.user_id,
            "appid": str(secrets.randbits(64)),
            "channel": "a100900101016",
            "country": "US",
            "cv": "151689_9.12.5",
            "device": "android_32",
            "device_type": "android_phone",
            "lang": "en_US",
            "timezone": "Europe/Paris",
            "v": "2.0",
            "r": str(uuid.uuid4()),
        }
    )
    url = f"https://{config.WEARABLES_AUTHORITY}{path}?{query}"

    request = Request(
        url=url,
        method="GET",
        headers={
            "apptoken": session.app_token,
            "User-Agent": "Zepp/9.12.5 (Pixel 4; Android 12; Density/2.75)",
            "appname": "com.huami.midong",
            "appplatform": "android_phone",
            "hm-privacy-diagnostics": "false",
            "hm-privacy-ceip": "true",
            "x-request-id": str(uuid.uuid4()),
            "accept-encoding": "gzip",
        },
    )

    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310
            raw_body = response.read()
            content_encoding = response.headers.get("Content-Encoding", "").lower()
            if "gzip" in content_encoding:
                try:
                    raw_body = gzip.decompress(raw_body)
                except OSError:
                    # Keep original payload if server header is inaccurate.
                    pass
            body = raw_body.decode("utf-8", errors="replace")
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code in (401, 403):
            raise ApiAuthError(f"Token rejected ({exc.code})") from exc
        raise ApiError(f"HTTP {exc.code}: {body[:200]}") from exc
    except URLError as exc:
        raise ApiError(f"Network error: {exc.reason}") from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ApiError("Invalid JSON payload returned by wearables API") from exc

    if not isinstance(parsed, dict):
        raise ApiError("Unexpected wearables response type")

    items = parsed.get("items")
    if items is None:
        return []

    if not isinstance(items, list):
        raise ApiError("Invalid wearables payload: items should be a list")

    wearables: list[Wearable] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        wearables.append(parse_wearable_item(item))

    if verbose:
        print(f"[api] fetched {len(wearables)} wearables")

    return wearables


def parse_wearable_item(item: dict[str, object]) -> Wearable:
    additional_info_raw = item.get("additionalInfo")
    additional_info = _parse_additional_info(additional_info_raw)

    return Wearable(
        device_id=_as_str(item.get("deviceId")),
        product_id=_as_str(additional_info.get("productId")),
        device_source=_as_int(item.get("deviceSource")),
        product_version=_as_str(additional_info.get("productVersion")),
        firmware_version=_as_str(item.get("firmwareVersion")),
        hardware_version=_as_str(additional_info.get("hardwareVersion")),
        serial_number=_as_str(additional_info.get("sn")),
        mac_address=_as_str(item.get("macAddress")),
        auth_key=_as_str(additional_info.get("auth_key")),
    )


def _parse_additional_info(value: object) -> dict[str, object]:
    if isinstance(value, dict):
        return value

    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return parsed

    return {}


def _as_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _as_int(value: object) -> int | None:
    return value if isinstance(value, int) else None
