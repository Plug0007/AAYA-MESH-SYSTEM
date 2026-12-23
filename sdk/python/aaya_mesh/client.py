"""MQTT telemetry subscriber for AAYA-MESH."""

from typing import Callable, Optional

import paho.mqtt.client as mqtt

from .models import SensorTelemetry, parse_sensor_payload


class AayaClient:
    def __init__(
        self,
        host: str,
        port: int = 1883,
        topic: str = "mesh/node/+/sensor",
        keepalive: int = 60,
    ) -> None:
        if not host:
            raise ValueError("MQTT host is required")
        self.host = host
        self.port = port
        self.topic = topic
        self.keepalive = keepalive
        self._sensor_callback: Optional[Callable[[SensorTelemetry], None]] = None
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def on_sensor_data(self, callback: Callable[[SensorTelemetry], None]):
        self._sensor_callback = callback
        return callback

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            client.subscribe(self.topic)

    def _on_message(self, client, userdata, message):
        try:
            telemetry = parse_sensor_payload(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return
        if self._sensor_callback is not None:
            self._sensor_callback(telemetry)

    def connect(self) -> None:
        self._client.connect(self.host, self.port, self.keepalive)

    def loop_forever(self) -> None:
        self._client.loop_forever()

    def disconnect(self) -> None:
        self._client.disconnect()
