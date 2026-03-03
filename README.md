# HuaFetchPC

PC CLI utility to fetch paired Huami/Zepp devices and auth keys.

It provides:
- Zepp/Amazfit authentication (default, via `huami-token`)
- Wearables fetch + terminal table display
- JSON export
- Local session cache to avoid re-login every run

## Requirements

- Python `>=3.11`
- Internet access to Huami/Zepp endpoints

## Installation

```bash
cd /home/kassabji/workspace/HuaFetchPC
python -m venv .venv
.venv/bin/python -m pip install -U pip
.venv/bin/python -m pip install -e .
```

## Quick Start

Default flow (recommended): Zepp login

```bash
cd /home/kassabji/workspace/HuaFetchPC
.venv/bin/python -m huafetchpc fetch --verbose --output /tmp/huafetchpc_run1.json
```

The command will:
1. Ask for Zepp email/phone + password
2. Authenticate and fetch devices
3. Print a table in terminal
4. Save JSON export

## Authentication

- Zepp/Amazfit only
- Implemented via the maintained `huami-token` package

## CLI Usage

```bash
.venv/bin/python -m huafetchpc fetch --help
```

Main options:
- `--output <path>`: write JSON export
- `--no-cache`: ignore cached session and force re-login
- `--cache-file <path>`: custom cache location
- `--timeout <sec>`: HTTP timeout
- `--country-code <code>`: country code sent to login API
- `--verbose`: technical logs

## Session Cache

Default cache file:
- `~/.config/huafetchpc/session.json`

Behavior:
- cache used automatically when valid
- on token rejection, cache is deleted and interactive login restarts

## JSON Output Schema

Top-level:
- `user_id`
- `fetched_at` (ISO 8601 UTC)
- `source`
- `wearables` (list)

Wearable fields:
- `device_id`
- `product_id`
- `device_source`
- `product_version`
- `firmware_version`
- `hardware_version`
- `serial_number`
- `mac_address`
- `auth_key`
- `signed_auth_key` (`0x...` when available)

## Troubleshooting

- `No module named huami_token`:
  - install dependencies in venv (`pip install -e .`)
- `Invalid JSON payload returned by wearables API`:
  - update to latest version (gzip responses are handled)

## Security Notes

- Credentials are entered interactively and not written to repo files
- Session token cache is local; on Unix it is stored with restricted permissions (`0600`)
