"""SQLite persistence for validated telemetry."""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

class TelemetryStore:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS nodes(
              node_id TEXT PRIMARY KEY, reported_status TEXT, last_seen_at TEXT NOT NULL,
              last_heartbeat_at TEXT, last_sensor_at TEXT, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS telemetry(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              node_id TEXT NOT NULL REFERENCES nodes(node_id),
              temperature REAL NOT NULL, humidity REAL NOT NULL,
              device_timestamp INTEGER NOT NULL, received_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_telemetry_node_received
              ON telemetry(node_id, received_at DESC);
            """)

    def record_heartbeat(self, node_id: str) -> None:
        now = utc_now()
        with self._connect() as db:
            db.execute("""INSERT INTO nodes(node_id,reported_status,last_seen_at,last_heartbeat_at,created_at)
              VALUES(?,'online',?,?,?) ON CONFLICT(node_id) DO UPDATE SET
              last_seen_at=excluded.last_seen_at,last_heartbeat_at=excluded.last_heartbeat_at,
              reported_status='online'""", (node_id,now,now,now))

    def record_status(self, node_id: str, status: str) -> None:
        now = utc_now()
        with self._connect() as db:
            db.execute("""INSERT INTO nodes(node_id,reported_status,last_seen_at,created_at)
              VALUES(?,?,?,?) ON CONFLICT(node_id) DO UPDATE SET
              reported_status=excluded.reported_status,last_seen_at=excluded.last_seen_at""",
              (node_id,status,now,now))

    def record_telemetry(self, node_id: str, temperature: float, humidity: float, device_timestamp: int) -> None:
        now = utc_now()
        with self._connect() as db:
            db.execute("""INSERT INTO nodes(node_id,reported_status,last_seen_at,last_sensor_at,created_at)
              VALUES(?,'online',?,?,?) ON CONFLICT(node_id) DO UPDATE SET
              reported_status='online',last_seen_at=excluded.last_seen_at,last_sensor_at=excluded.last_sensor_at""",
              (node_id,now,now,now))
            db.execute("""INSERT INTO telemetry(node_id,temperature,humidity,device_timestamp,received_at)
              VALUES(?,?,?,?,?)""", (node_id,temperature,humidity,device_timestamp,now))

    def list_nodes(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows=db.execute("""SELECT n.*,t.temperature,t.humidity,t.device_timestamp,
              t.received_at AS latest_telemetry_received_at FROM nodes n
              LEFT JOIN telemetry t ON t.id=(SELECT id FROM telemetry WHERE node_id=n.node_id ORDER BY id DESC LIMIT 1)
              ORDER BY n.node_id""").fetchall()
        return [dict(r) for r in rows]

    def get_node(self,node_id: str) -> dict[str,Any] | None:
        with self._connect() as db:
            row=db.execute("SELECT * FROM nodes WHERE node_id=?",(node_id,)).fetchone()
        return dict(row) if row else None

    def latest_telemetry(self,node_id: str) -> dict[str,Any] | None:
        with self._connect() as db:
            row=db.execute("""SELECT node_id,temperature,humidity,device_timestamp,received_at
              FROM telemetry WHERE node_id=? ORDER BY id DESC LIMIT 1""",(node_id,)).fetchone()
        return dict(row) if row else None

    def telemetry_history(self,node_id: str,limit: int=20) -> list[dict[str,Any]]:
        bounded=max(1,min(int(limit),500))
        with self._connect() as db:
            rows=db.execute("""SELECT node_id,temperature,humidity,device_timestamp,received_at
              FROM telemetry WHERE node_id=? ORDER BY id DESC LIMIT ?""",(node_id,bounded)).fetchall()
        return [dict(r) for r in rows]
