# Security Policy

## Reporting

Do not publish exploitable vulnerabilities, credentials or private network details
in public issues. Report security concerns privately to the repository maintainer
through GitHub's private vulnerability reporting feature when available.

## Current security limitations

The current firmware uses a simple additive packet checksum. This detects some
accidental corruption but does not authenticate senders or protect confidentiality.

The current MQTT transport uses a plain Wi-Fi client and must not be treated as
TLS-protected. Use a trusted, access-controlled broker on a network you control.
Do not expose the command topic to untrusted clients.

Remote actuator commands are limited to the firmware's existing command set.
Do not connect safety-critical actuators to this prototype.

## Credentials

- Never commit credentials.
- Copy `AAYA_MESH_CODE/aaya_secrets.example.h` to
  `AAYA_MESH_CODE/aaya_secrets.h` and keep the latter local.
- Rotate any credential that has ever been committed to a public repository.
- Removing a credential from the latest commit does not remove it from Git history.
