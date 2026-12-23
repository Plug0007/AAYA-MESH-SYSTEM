"""Environment-backed configuration."""
from dataclasses import dataclass
import os
from pathlib import Path

def _as_bool(value: str, *, name: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}: return True
    if normalized in {"0", "false", "no", "off"}: return False
    raise ValueError(f"{name} must be a boolean value")

@dataclass(frozen=True)
class Settings:
    mqtt_host: str
    mqtt_port: int
    mqtt_username: str | None
    mqtt_password: str | None
    mqtt_tls: bool
    mqtt_keepalive: int
    database_path: Path
    stale_after_seconds: int

    @classmethod
    def from_env(cls) -> "Settings":
        host = os.getenv("AAYA_MQTT_HOST", "").strip()
        if not host: raise ValueError("AAYA_MQTT_HOST is required")
        tls = _as_bool(os.getenv("AAYA_MQTT_TLS", "false"), name="AAYA_MQTT_TLS")
        port = int(os.getenv("AAYA_MQTT_PORT", "8883" if tls else "1883"))
        keepalive = int(os.getenv("AAYA_MQTT_KEEPALIVE", "60"))
        stale = int(os.getenv("AAYA_STALE_AFTER_SECONDS", "60"))
        if not 1 <= port <= 65535: raise ValueError("AAYA_MQTT_PORT must be between 1 and 65535")
        if keepalive < 5: raise ValueError("AAYA_MQTT_KEEPALIVE must be at least 5")
        if stale < 1: raise ValueError("AAYA_STALE_AFTER_SECONDS must be positive")
        default_db = Path.home() / ".local" / "share" / "aaya-mesh" / "telemetry.sqlite3"
        return cls(host, port, os.getenv("AAYA_MQTT_USERNAME") or None,
                   os.getenv("AAYA_MQTT_PASSWORD") or None, tls, keepalive,
                   Path(os.getenv("AAYA_MESH_DB_PATH", str(default_db))).expanduser(), stale)
