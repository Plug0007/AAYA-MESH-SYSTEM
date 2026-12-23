from aaya_mesh_mcp.store import TelemetryStore

def test_store_persists_nodes_and_telemetry(tmp_path):
    path=tmp_path/"telemetry.db"; store=TelemetryStore(path)
    store.record_heartbeat("node_1"); store.record_telemetry("node_1",24.5,52.0,1234)
    reopened=TelemetryStore(path); node=reopened.get_node("node_1")
    assert node is not None and node["last_heartbeat_at"] is not None
    assert reopened.latest_telemetry("node_1")["temperature"]==24.5
    assert reopened.latest_telemetry("node_1")["humidity"]==52.0
    assert len(reopened.telemetry_history("node_1",10))==1

def test_history_limit_is_bounded(tmp_path):
    store=TelemetryStore(tmp_path/"telemetry.db")
    for i in range(4): store.record_telemetry("node_2",20+i,40,i)
    assert len(store.telemetry_history("node_2",2))==2
    assert len(store.telemetry_history("node_2",10000))==4
