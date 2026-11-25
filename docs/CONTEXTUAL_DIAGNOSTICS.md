# ZEAL-015 — Contextual Diagnostics
Version 0.1 | 2026-11-25 | Draft
Owner requested visible Diagnose button now, detailed diagnostic implementation later.
DGN-001 Reserve consistent context-sensitive Diagnose button on room, zone, source, DHW, schedule and equipment views from initial UI design. Until implemented clearly label unavailable functionality; no fabricated results.
DGN-002 Explain current demand and control decision in plain language; distinguish zero/satisfied, unknown, inhibited, requested and confirmed delivery.
DGN-003 Trace actual decision through schedule, overrides, occupancy, tariff, sensor validity/freshness, source availability, controller, ownership, arbitration, safety interlocks and command confirmation. Show blocking and contributing reasons, affected entity and timestamp; distinguish evidence from suspected cause.
DGN-004 Show actionable next steps and relevant equipment detail; distinguish normal operation from faults. Unknown cause explicitly reported; no invented root cause.
DGN-005 Read-only diagnostics, no automatic resets, equipment commands, safety bypass or configuration changes. Diagnosis must not delay safety processing.
DGN-006 Capture structured decision reason codes and bounded relevant evidence from initial core design so later UI can explain historical/current decisions; use existing LOG retention and independent active fault state.
DGN-007 Export user-reviewed sanitised contextual report via common discovery/report infrastructure; no automatic upload.
DGN-008 Test normal zero demand, missing/stale sensor, fallback, unavailable source/controller, holiday/override, tariff, shared plant, safety lockout, command rejection, multiple simultaneous causes and missing evidence.
Cross references: ZEAL-014 ECR-006–012, ZEAL-007, ZEAL-005, LOG requirements. Detailed UI, reason schema, RTM and implementation pending. No physical control authorized.
