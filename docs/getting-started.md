# Getting started

## Hardware

The initial build profile targets the LilyGo T3-S3 with an SX1262 radio. The
PlatformIO board identifier is `lilygo-t3-s3`. Verify the exact board revision
and radio module fitted to your device before flashing.

The firmware currently contains board-specific radio pin definitions. Do not
assume the same configuration applies to other T3-S3 radio variants.

## Configure credentials

Copy the example:

```bash
cp AAYA_MESH_CODE/aaya_secrets.example.h AAYA_MESH_CODE/aaya_secrets.h
```

Edit the local file with your Wi-Fi and MQTT settings. It is ignored by Git.
The MQTT host is intentionally empty by default; configure a broker you control.

## Build node firmware

Install PlatformIO:

```bash
python -m pip install platformio
```

Build a sink gateway:

```bash
pio run -e lilygo-t3-s3-sink
```

Build a collector node:

```bash
pio run -e lilygo-t3-s3-collector
```

Upload to a connected board with:

```bash
pio run -e lilygo-t3-s3-sink -t upload
# or
pio run -e lilygo-t3-s3-collector -t upload
```

The default role is sink. Do not use a relay role: multi-hop forwarding is not
implemented yet.

## Python SDK

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e "./sdk/python[dev]"
python -m pytest sdk/python/tests -v
```

See [the Python SDK guide](../sdk/python/README.md) for the MQTT subscriber example.

## Current limitations

The repository has collector/sink packet handling, but relay forwarding and
multi-hop route management are not implemented in the inspected firmware.
Humidity is currently a placeholder (reported as zero) in the LM35 sensor module.
The sample MQTT humidity value is therefore not a real humidity measurement.
Treat this as an experimental telemetry platform until those capabilities are
implemented and tested on physical nodes.
