# Contributing to AAYA-MESH

AAYA-MESH is an open-source LoRa telemetry project. Contributions should be
small, testable and supported by hardware or automated evidence.

## Before opening an issue

- Search existing issues and discussions.
- Include board model/revision and radio variant.
- Include the firmware commit, build environment and complete relevant logs.
- Never include Wi-Fi passwords, MQTT credentials, API keys or private broker URLs.

## Development setup

```bash
python -m pip install platformio
pio run -e lilygo-t3-s3

python -m venv .venv
source .venv/bin/activate
python -m pip install -e "./sdk/python[dev]"
python -m pytest sdk/python/tests -v
```

## Pull requests

- Explain the problem and the behavior change.
- Keep unrelated refactors out of the PR.
- Add or update tests for protocol and SDK behavior.
- State whether hardware testing was performed; include board revision and radio frequency.
- Do not claim multi-hop mesh, security, delivery guarantees or hardware compatibility without evidence.
- Do not commit local secrets or generated build output.

## Hardware safety

Connect the correct antenna before transmitting. Confirm the board's radio variant
and the radio-frequency rules applicable in your country before testing.
