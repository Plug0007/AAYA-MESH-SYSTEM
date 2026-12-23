"""Validated telemetry models for AAYA-MESH."""

from dataclasses import dataclass
import json
from typing import Any, Dict


@dataclass(frozen=True)
class SensorTelemetry:
    node: str
    temperature: float
    humidity: float
    timestamp: int

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "SensorTelemetry":
        required = ("node", "temperature", "humidity", "timestamp")
        missing = [key for key in required if key not in payload]
        if missing:
            raise ValueError("Missing telemetry fields: " + ", ".join(missing))

        node = payload["node"]
        temperature = payload["temperature"]
        humidity = payload["humidity"]
        timestamp = payload["timestamp"]

        if not isinstance(node, str) or not node.strip():
            raise ValueError("node must be a non-empty string")
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
            raise ValueError("temperature must be numeric")
        if isinstance(humidity, bool) or not isinstance(humidity, (int, float)):
            raise ValueError("humidity must be numeric")
        if isinstance(timestamp, bool) or not isinstance(timestamp, int):
            raise ValueError("timestamp must be an integer")

        return cls(
            node=node,
            temperature=float(temperature),
            humidity=float(humidity),
            timestamp=timestamp,
        )


def parse_sensor_payload(payload: str) -> SensorTelemetry:
    try:
        decoded = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid sensor JSON payload") from exc
    if not isinstance(decoded, dict):
        raise ValueError("Sensor payload must be a JSON object")
    return SensorTelemetry.from_dict(decoded)
