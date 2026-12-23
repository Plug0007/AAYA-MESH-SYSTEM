from types import SimpleNamespace
import pytest
from aaya_mesh_mcp.config import Settings
from aaya_mesh_mcp.mqtt_ingest import MqttIngestor
from aaya_mesh_mcp.store import TelemetryStore

@pytest.fixture
def ingestor(tmp_path):
    settings=Settings("localhost",1883,None,None,False,60,tmp_path/"telemetry.db",60)
    store=TelemetryStore(settings.database_path)
    return MqttIngestor(settings,store),store

def message(topic,payload): return SimpleNamespace(topic=topic,payload=payload)

def test_sensor_message_validated_and_stored(ingestor):
    worker,store=ingestor
    worker._on_message(None,None,message("mesh/node/node_a/sensor",
      b'{"node":"node_a","temperature":25.5,"humidity":48,"timestamp":99}'))
    assert store.latest_telemetry("node_a")["temperature"]==25.5

def test_mismatched_or_out_of_range_payload_rejected(ingestor):
    worker,store=ingestor
    worker._on_message(None,None,message("mesh/node/node_a/sensor",
      b'{"node":"node_b","temperature":25,"humidity":50,"timestamp":1}'))
    worker._on_message(None,None,message("mesh/node/node_a/sensor",
      b'{"node":"node_a","temperature":25,"humidity":150,"timestamp":1}'))
    assert store.latest_telemetry("node_a") is None

def test_heartbeat_and_status_recorded(ingestor):
    worker,store=ingestor
    worker._on_message(None,None,message("mesh/node/node_a/heartbeat",b"alive"))
    worker._on_message(None,None,message("mesh/node/node_a/status",b"offline"))
    node=store.get_node("node_a")
    assert node["last_heartbeat_at"] is not None and node["reported_status"]=="offline"
