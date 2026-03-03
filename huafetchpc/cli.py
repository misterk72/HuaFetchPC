"""CLI entrypoint and orchestration."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from . import api, auth, cache, config
from .models import SessionToken, Wearable


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "fetch":
        return _run_fetch(args)

    parser.print_help()
    return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="huafetchpc", description="Fetch Huami paired wearables from PC")
    subparsers = parser.add_subparsers(dest="command")

    fetch_parser = subparsers.add_parser("fetch", help="Authenticate and fetch wearables")
    fetch_parser.add_argument("--output", type=str, default=None, help="Write output JSON file")
    fetch_parser.add_argument("--no-cache", action="store_true", help="Ignore local cache and force login")
    fetch_parser.add_argument("--cache-file", type=str, default=config.DEFAULT_CACHE_PATH, help="Session cache file")
    fetch_parser.add_argument("--timeout", type=float, default=config.DEFAULT_TIMEOUT, help="HTTP timeout in seconds")
    fetch_parser.add_argument("--country-code", type=str, default=config.DEFAULT_COUNTRY_CODE, help="Country code sent to login API")
    fetch_parser.add_argument("--port", type=int, default=config.DEFAULT_PORT, help="Deprecated: ignored in manual auth mode")
    fetch_parser.add_argument(
        "--auth-method",
        type=str,
        choices=["zepp", "xiaomi"],
        default=config.DEFAULT_AUTH_METHOD,
        help="Authentication backend (default: zepp)",
    )
    fetch_parser.add_argument("--verbose", action="store_true", help="Enable verbose logs")

    return parser


def _run_fetch(args: argparse.Namespace) -> int:
    session: SessionToken | None = None

    if not args.no_cache:
        session = cache.load_session(args.cache_file)
        if args.verbose and session:
            print("[cache] loaded cached session")

    if session is not None:
        try:
            wearables = api.fetch_wearables(session=session, timeout=args.timeout, verbose=args.verbose)
            _render_and_export(session=session, wearables=wearables, output=args.output)
            return 0
        except api.ApiAuthError:
            if args.verbose:
                print("[cache] cached token rejected, deleting cache and retrying with interactive login")
            cache.delete_session(args.cache_file)
        except api.ApiError as exc:
            print(f"API error: {exc}", file=sys.stderr)
            return 1

    try:
        session = auth.authenticate_interactive(
            timeout=args.timeout,
            country_code=args.country_code,
            port=args.port,
            verbose=args.verbose,
            auth_method=args.auth_method,
        )
        cache.save_session(args.cache_file, session)
        if args.verbose:
            print(f"[cache] session saved to {args.cache_file}")

        wearables = api.fetch_wearables(session=session, timeout=args.timeout, verbose=args.verbose)
    except auth.AuthError as exc:
        print(f"Authentication error: {exc}", file=sys.stderr)
        return 1
    except api.ApiAuthError as exc:
        print(f"Authentication token rejected after login: {exc}", file=sys.stderr)
        return 1
    except api.ApiError as exc:
        print(f"API error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"I/O error: {exc}", file=sys.stderr)
        return 2

    _render_and_export(session=session, wearables=wearables, output=args.output)
    return 0


def _render_and_export(*, session: SessionToken, wearables: list[Wearable], output: str | None) -> None:
    payload = {
        "user_id": session.user_id,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": config.WEARABLES_AUTHORITY,
        "wearables": [wearable.to_dict() for wearable in wearables],
    }

    _print_table(wearables)

    if output:
        with open(output, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, indent=2, ensure_ascii=False)
        print(f"\nJSON export written to: {output}")


def _print_table(wearables: list[Wearable]) -> None:
    headers = ["device_id", "product_id", "serial_number", "mac_address", "signed_auth_key"]
    rows: list[list[str]] = []

    for wearable in wearables:
        rows.append(
            [
                _safe(wearable.device_id),
                _safe(wearable.product_id),
                _safe(wearable.serial_number),
                _safe(wearable.mac_address),
                _safe(wearable.signed_auth_key),
            ]
        )

    widths = [len(header) for header in headers]
    for row in rows:
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))

    def _fmt(row: list[str]) -> str:
        return " | ".join(value.ljust(widths[idx]) for idx, value in enumerate(row))

    print(_fmt(headers))
    print("-+-".join("-" * width for width in widths))

    if not rows:
        print("(no wearables)")
        return

    for row in rows:
        print(_fmt(row))


def _safe(value: str | None) -> str:
    return value if value else ""
