from huafetchpc.models import Wearable


def test_signed_auth_key() -> None:
    wearable = Wearable(
        device_id=None,
        product_id=None,
        device_source=None,
        product_version=None,
        firmware_version=None,
        hardware_version=None,
        serial_number=None,
        mac_address=None,
        auth_key="ABCDEF",
    )

    assert wearable.signed_auth_key == "0xABCDEF"
