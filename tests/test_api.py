from huafetchpc.api import parse_wearable_item


def test_parse_wearable_item_with_valid_additional_info() -> None:
    item = {
        "deviceId": "dev-1",
        "deviceSource": 2,
        "firmwareVersion": "1.2.3",
        "macAddress": "AA:BB:CC:DD:EE:FF",
        "additionalInfo": '{"productId":"P1","productVersion":"2.0","hardwareVersion":"H1","sn":"SN-1","auth_key":"A1B2"}',
    }

    wearable = parse_wearable_item(item)

    assert wearable.device_id == "dev-1"
    assert wearable.product_id == "P1"
    assert wearable.serial_number == "SN-1"
    assert wearable.auth_key == "A1B2"


def test_parse_wearable_item_with_malformed_additional_info() -> None:
    item = {
        "deviceId": "dev-2",
        "additionalInfo": "{not-json}",
    }

    wearable = parse_wearable_item(item)

    assert wearable.device_id == "dev-2"
    assert wearable.product_id is None
    assert wearable.auth_key is None
