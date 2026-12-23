import pytest
from aaya_mesh_mcp.config import Settings

def test_settings_requires_broker(monkeypatch):
    monkeypatch.delenv("AAYA_MQTT_HOST",raising=False)
    with pytest.raises(ValueError,match="AAYA_MQTT_HOST"): Settings.from_env()

def test_settings_reads_tls_and_database(monkeypatch,tmp_path):
    monkeypatch.setenv("AAYA_MQTT_HOST","localhost")
    monkeypatch.setenv("AAYA_MQTT_TLS","true")
    monkeypatch.setenv("AAYA_MESH_DB_PATH",str(tmp_path/"mesh.db"))
    settings=Settings.from_env()
    assert settings.mqtt_tls and settings.mqtt_port==8883
    assert settings.database_path==tmp_path/"mesh.db"
