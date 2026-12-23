import pytest

from aaya_mesh.models import SensorTelemetry, parse_sensor_payload


def test_parse_valid_sensor_payload():
    item = parse_sensor_payload(
        '{"node":"a1b2","temperature":25.5,"humidity":60,"timestamp":37538}'
    )
    assert item == SensorTelemetry("a1b2", 25.5, 60.0, 37538)


@pytest.mark.parametrize(
    "payload",
    [
        '{"node":"a1","temperature":25.5,"humidity":60}',
        '{"node":"","temperature":25.5,"humidity":60,"timestamp":1}',
        '{"node":"a1","temperature":"warm","humidity":60,"timestamp":1}',
        '[]',
        '{not-json}',
    ],
)
def test_reject_invalid_sensor_payload(payload):
    with pytest.raises(ValueError):
        parse_sensor_payload(payload)


def test_reject_boolean_as_number():
    with pytest.raises(ValueError):
        SensorTelemetry.from_dict(
            {"node": "a1", "temperature": True, "humidity": 60, "timestamp": 1}
        )
