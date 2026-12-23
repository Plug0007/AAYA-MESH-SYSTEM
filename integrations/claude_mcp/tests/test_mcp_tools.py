from aaya_mesh_mcp import server
from aaya_mesh_mcp.config import Settings
from aaya_mesh_mcp.store import TelemetryStore

def test_read_only_tools_return_node_data(tmp_path,monkeypatch):
    store=TelemetryStore(tmp_path/"tools.db")
    store.record_heartbeat("node_a"); store.record_telemetry("node_a",22.0,45.0,500)
    settings=Settings("localhost",1883,None,None,False,60,tmp_path/"tools.db",60)
    monkeypatch.setattr(server,"STORE",store); monkeypatch.setattr(server,"SETTINGS",settings)
    assert server.list_nodes()["count"]==1
    assert server.get_node_status("node_a")["found"] is True
    assert server.get_latest_telemetry("node_a")["telemetry"]["temperature"]==22.0
    assert server.get_telemetry_history("node_a",5)["count"]==1
    assert server.get_network_overview()["topology_available"] is False
    assert server.diagnose_node("node_a")["connection_state"]=="online"

def test_node_id_validation_rejects_injection():
    try: server.get_node_status("../other")
    except ValueError: pass
    else: raise AssertionError("invalid node id accepted")
