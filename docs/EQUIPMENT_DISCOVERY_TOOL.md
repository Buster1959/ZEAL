# ZEAL Equipment Discovery Tool (ZEDT)
Version 0.2 | 2026-11-25 | Owner approved initial implementation
## Purpose
Standalone read-only discovery utility for Home Assistant equipment onboarding, starting with Vaillant and extending to other manufacturers. No ZEAL installation required.
## Requirements
ZEDT-001 Select integration/devices and explicitly related entities; no indiscriminate whole-home export.
ZEDT-002 Collect available manufacturer/model, firmware, integration and HA versions, entity registry metadata (including disabled entities where accessible), state attributes, units, modes, limits, increments, feature flags and exposed action schemas. Disabled entities are not enabled by discovery.
ZEDT-003 Record provenance and distinguish advertised, observed, verified, unsupported and unknown capabilities. Action schema is not evidence of safe or successful device control.
ZEDT-004 Strictly read-only: no equipment commands, configuration changes, automatic entity enabling or fault resets. Optional bounded passive observation with user-selected duration; no background promise or automatic upload.
ZEDT-005 Local output: versioned machine-readable JSON plus human-readable summary; timestamps, missing data and collection errors explicit.
ZEDT-006 Allowlist collected fields; redact credentials, tokens, serials, addresses, location, personal names and unrelated entities; pseudonymize identifiers consistently where feasible. User previews before sharing. No automatic telemetry.
ZEDT-007 Use least privilege supported by HA; registry/action metadata may require administrative access. Document limitations and revoke temporary credentials; do not export credentials.
ZEDT-008 Produce candidate equipment capability profile with evidence and unknowns; separately approve controlled testing and commissioning. Never infer safe limits or independent protections from discovery alone.
ZEDT-009 Compatibility records scoped to equipment model, integration/version, firmware and tested functions; avoid manufacturer-wide compatibility claims.
ZEDT-010 Validate script and sanitization on virtual fixtures and Vaillant first; version and document distribution, supported HA versions and execution method.
## Workflow
Request -> local discovery -> user review/share -> capability assessment -> adapter/profile design -> virtual tests -> passive monitoring -> explicitly approved controlled tests -> compatibility record.
## Open decisions
Execution mechanism, HA API access and permissions, schema, redaction rules, observation limits, compatibility library location. No script implemented or live access authorized. Add to architecture, RTM and test plan after approval.

## Approved implementation direction
Standalone Python CLI, REST GET and explicitly allowlisted WebSocket read requests, interactive device/entity selection, optional bounded passive observation, local sanitised preview and export. Temporary token entered without echo; no token in reports. No live equipment writes authorized. Compatibility profiles require separate review. Initial CLI rather than graphical UI; fixture testing before live use.
