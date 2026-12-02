# Security Policy

## Reporting a Vulnerability

If you discover a security or privacy issue in LangVoi Voice Studio (Online Edition), please report it privately to:

- Email: `contact.princesanchela@gmail.com`

Please include steps to reproduce, affected version/tag, and potential impact. Do not open public issues for unpatched security vulnerabilities.

## Privacy & Telemetry Notes

- Telemetry is strictly opt-in (`consent_granted` defaults to `False` in `core/telemetry.py`).
- Audio buffers and acoustic calculations run locally in memory unless online speech recognition or translation is explicitly invoked.
