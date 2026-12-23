"""Read-only MQTT subscriber and strict payload validation."""
import json, math, re, ssl
from typing import Any
import paho.mqtt.client as mqtt
from .config import Settings
from .store import TelemetryStore

_NODE_ID=re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_TOPICS=("mesh/node/+/sensor","mesh/node/+/heartbeat","mesh/node/+/status")
_MAX_PAYLOAD_BYTES=16*1024

class MqttIngestor:
    def __init__(self,settings: Settings,store: TelemetryStore) -> None:
        self.settings,self.store=settings,store
        self.client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="aaya-claude-mcp-readonly",protocol=mqtt.MQTTv311)
        if settings.mqtt_username: self.client.username_pw_set(settings.mqtt_username,settings.mqtt_password)
        if settings.mqtt_tls: self.client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
        self.client.on_connect,self.client.on_message=self._on_connect,self._on_message
        self.client.reconnect_delay_set(min_delay=1,max_delay=30)

    def start(self) -> None:
        self.client.connect_async(self.settings.mqtt_host,self.settings.mqtt_port,self.settings.mqtt_keepalive)
        self.client.loop_start()

    def stop(self) -> None:
        self.client.disconnect()
        self.client.loop_stop()

    def _on_connect(self,client,userdata,flags,reason_code,properties) -> None:
        if reason_code==0:
            for topic in _TOPICS: client.subscribe(topic,qos=0)

    def _on_message(self,client,userdata,message) -> None:
        if len(message.payload)>_MAX_PAYLOAD_BYTES: return
        parts=message.topic.split("/")
        if len(parts)!=4 or parts[:2]!=["mesh","node"]: return
        node_id,kind=parts[2],parts[3]
        if not _NODE_ID.fullmatch(node_id): return
        try:
            if kind=="heartbeat": self.store.record_heartbeat(node_id)
            elif kind=="status":
                status=message.payload.decode("utf-8").strip().lower()
                if status in {"online","offline"}: self.store.record_status(node_id,status)
            elif kind=="sensor": self._record_sensor(node_id,json.loads(message.payload.decode("utf-8")))
        except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError):
            return

    def _record_sensor(self,topic_node_id: str,payload: Any) -> None:
        if not isinstance(payload,dict): raise ValueError("sensor payload must be a JSON object")
        node_id,temperature,humidity,timestamp=(payload.get(k) for k in ("node","temperature","humidity","timestamp"))
        if node_id!=topic_node_id: raise ValueError("payload node does not match MQTT topic")
        if isinstance(temperature,bool) or not isinstance(temperature,(int,float)): raise ValueError("temperature must be numeric")
        if isinstance(humidity,bool) or not isinstance(humidity,(int,float)): raise ValueError("humidity must be numeric")
        if isinstance(timestamp,bool) or not isinstance(timestamp,int) or timestamp<0: raise ValueError("timestamp must be a non-negative integer")
        temperature,humidity=float(temperature),float(humidity)
        if not math.isfinite(temperature) or not -100<=temperature<=200: raise ValueError("temperature outside accepted bounds")
        if not math.isfinite(humidity) or not 0<=humidity<=100: raise ValueError("humidity outside accepted bounds")
        self.store.record_telemetry(node_id,temperature,humidity,timestamp)
