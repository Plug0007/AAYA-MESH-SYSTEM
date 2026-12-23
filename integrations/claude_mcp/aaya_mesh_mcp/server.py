"""Read-only MCP server for AAYA-MESH."""
from datetime import datetime,timezone
import logging,re,sys
from typing import Any
from mcp.server.fastmcp import FastMCP
from .config import Settings
from .mqtt_ingest import MqttIngestor
from .store import TelemetryStore

logging.basicConfig(stream=sys.stderr,level=logging.INFO)
logger=logging.getLogger("aaya_mesh_mcp")
mcp=FastMCP("AAYA-MESH")
STORE: TelemetryStore | None=None
SETTINGS: Settings | None=None
_NODE_ID=re.compile(r"^[A-Za-z0-9_-]{1,64}$")

def _store() -> TelemetryStore:
    if STORE is None: raise RuntimeError("MCP store has not been initialized")
    return STORE

def _validate_node_id(node_id: str) -> str:
    if not _NODE_ID.fullmatch(node_id): raise ValueError("invalid node_id")
    return node_id

def _freshness(node: dict[str,Any]) -> str:
    if SETTINGS is None: return "unknown"
    seen=datetime.fromisoformat(node["last_seen_at"])
    age=(datetime.now(timezone.utc)-seen).total_seconds()
    if node.get("reported_status")=="offline": return "offline"
    return "online" if age<=SETTINGS.stale_after_seconds else "stale"

@mcp.tool()
def list_nodes() -> dict[str,Any]:
    """List MQTT-observed nodes and latest readings."""
    nodes=_store().list_nodes()
    return {"count":len(nodes),"nodes":[{**n,"connection_state":_freshness(n)} for n in nodes]}

@mcp.tool()
def get_node_status(node_id: str) -> dict[str,Any]:
    """Get reported status and last-seen timestamps."""
    node=_store().get_node(_validate_node_id(node_id))
    return {"found":node is not None,**(node or {"node_id":node_id}),**({"connection_state":_freshness(node)} if node else {})}

@mcp.tool()
def get_latest_telemetry(node_id: str) -> dict[str,Any]:
    """Get the most recently received sensor reading."""
    reading=_store().latest_telemetry(_validate_node_id(node_id))
    return {"found":reading is not None,"telemetry":reading}

@mcp.tool()
def get_telemetry_history(node_id: str,limit: int=20) -> dict[str,Any]:
    """Get recent sensor readings; limit is clamped to 1-500."""
    node_id=_validate_node_id(node_id)
    readings=_store().telemetry_history(node_id,limit)
    return {"node_id":node_id,"count":len(readings),"readings":readings}

@mcp.tool()
def get_network_overview() -> dict[str,Any]:
    """Summarize observed nodes, not radio-neighbour topology."""
    nodes=_store().list_nodes()
    states=[_freshness(n) for n in nodes]
    return {"observed_nodes":len(nodes),"online_nodes":states.count("online"),
      "stale_nodes":states.count("stale"),"offline_nodes":states.count("offline"),
      "topology_available":False,"note":"Firmware does not publish verified relay or neighbour links."}

@mcp.tool()
def diagnose_node(node_id: str) -> dict[str,Any]:
    """Check telemetry freshness and heartbeat visibility."""
    node_id=_validate_node_id(node_id)
    node=_store().get_node(node_id)
    if node is None: return {"found":False,"node_id":node_id,"findings":["No MQTT messages observed for this node."]}
    state=_freshness(node); findings=[]
    if state=="offline": findings.append("Node last reported an offline status.")
    elif state=="stale": findings.append("No recent heartbeat, status or sensor message was received.")
    if not node.get("last_heartbeat_at"): findings.append("No heartbeat message observed.")
    if not node.get("last_sensor_at"): findings.append("No sensor telemetry observed.")
    if not findings: findings.append("No basic telemetry freshness issue detected.")
    return {"found":True,"node_id":node_id,"connection_state":state,
      "last_seen_at":node["last_seen_at"],"last_heartbeat_at":node.get("last_heartbeat_at"),
      "last_sensor_at":node.get("last_sensor_at"),"findings":findings}

def main() -> None:
    global STORE,SETTINGS
    SETTINGS=Settings.from_env()
    STORE=TelemetryStore(SETTINGS.database_path)
    ingestor=MqttIngestor(SETTINGS,STORE)
    logger.info("Starting read-only AAYA-MESH MQTT ingestion")
    ingestor.start()
    try: mcp.run(transport="stdio")
    finally: ingestor.stop()

if __name__=="__main__": main()
