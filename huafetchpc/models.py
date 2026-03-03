"""Datamodels used by HuaFetchPC."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SessionToken:
    login_token: str
    app_token: str
    user_id: str

    def to_dict(self) -> dict[str, str]:
        return {
            "login_token": self.login_token,
            "app_token": self.app_token,
            "user_id": self.user_id,
        }


@dataclass(slots=True)
class Wearable:
    device_id: str | None
    product_id: str | None
    device_source: int | None
    product_version: str | None
    firmware_version: str | None
    hardware_version: str | None
    serial_number: str | None
    mac_address: str | None
    auth_key: str | None

    @property
    def signed_auth_key(self) -> str | None:
        return f"0x{self.auth_key}" if self.auth_key else None

    def to_dict(self) -> dict[str, str | int | None]:
        return {
            "device_id": self.device_id,
            "product_id": self.product_id,
            "device_source": self.device_source,
            "product_version": self.product_version,
            "firmware_version": self.firmware_version,
            "hardware_version": self.hardware_version,
            "serial_number": self.serial_number,
            "mac_address": self.mac_address,
            "auth_key": self.auth_key,
            "signed_auth_key": self.signed_auth_key,
        }
