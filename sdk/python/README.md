# AAYA-MESH Python SDK

Initial developer SDK for consuming AAYA-MESH sensor telemetry over MQTT.

## Install

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e "./sdk/python[dev]"
```

## Subscribe

```python
from aaya_mesh import AayaClient

client = AayaClient(host="127.0.0.1", port=1883)

@client.on_sensor_data
def handle_sensor(data):
    print(data.node, data.temperature, data.humidity)

client.connect()
client.loop_forever()
```

The current firmware publishes to `mesh/node/{nodeID}/sensor` with
`node`, `temperature`, `humidity` and `timestamp` fields.

This SDK currently consumes telemetry only. It does not claim support for
remote commands, relay routing, authentication or TLS until those firmware
and broker capabilities are implemented and tested.
