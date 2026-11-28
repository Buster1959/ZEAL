# ZEAL-002 — System Architecture Specification
Version 0.2 | 2026-11-28 | Draft for owner approval
Dependencies: ZEAL-001-FR/NFR v0.3 and RTM. No implementation or physical control authorized.

## ARC-01 — Deployment and boundaries
ZEAL Core is a local Home Assistant custom integration (domain `zeal`) with responsive frontend and asynchronous backend. Editions are delivered as separately installable module integrations (`zeal_dhw`, `zeal_heat`, `zeal_flow`, later `zeal_dry`) that depend on Core and integrate only through the versioned Module Contract (ZEAL-018); see [ADR-001](adr/ADR-001-core-and-installable-modules.md). Standalone climate scheduling is a Core feature. Frontend framework remains open. Each HA installation is independent. No mandatory cloud dependency. Frontend uses authenticated HA interfaces; backend validates authorization, input and operating mode. UI never issues equipment service calls directly.
Trace: PR-001–005, PR-012, PR-015, UI-001, NFR-001/006, MC-001–011.

## ARC-02 — Shared services
Configuration/edition registry, scheduling, holiday, overrides, occupancy, energy/tariffs, diagnostics, licensing, equipment registry, arbitration and safety. All shared services reside in Core. Module controllers consume immutable state snapshots and publish typed intents, not HA service calls (MC-004). Safety rules required by module equipment are enforced by Core's safety service independently of module presence or licence (MC-006). Shared scheduler is available even without Schedule edition. Each module has independent lifecycle, subscriptions, bounded queues and fault handling; disable cancels pending intents and safely releases ownership. Shared safety service failure inhibits affected normal writes.
Trace: PR-002–011, SCH-001–014, HOL-001–010, OVR-001–010, HEAT-001–006.

## ARC-03 — Equipment topology
Stable internal IDs for property, floor, zone, room, energy source, equipment and entity bindings. Model many-to-many room/source relationships, primary/secondary/independent sources, shared plant dependencies and mutually exclusive operating groups. Validate topology and capabilities before activation. Independent ASHP and electric UFH may operate simultaneously; shared ASHP heating/cooling/DHW requests require arbitration. Preserve local floor limits and manufacturer controls. Meter/tariff association per source; distinguish measured and estimated energy. Unsupported equipment remains read-only.
Trace: SYS-001–008, PR-007/008, UI-002.

## ARC-04 — Equipment adapter
Read HA state and capability attributes, normalize units, track availability, freshness, supported modes, target limits/step and command confirmation. Unknown capabilities must not be guessed for safety-critical operations. Device-specific rounding/tolerance and bounded retries; unsupported range-only targets not silently converted. Distinguish own commands from external changes when evidence permits; uncertain ownership inhibits conflicting writes. External HA automations cannot be universally blocked by ZEAL: commissioning checks and user confirmation required.
Trace: SCH-010/011, DHW-001/002/007/008/014/015, OVR-008, HEAT-005.

## ARC-05 — Control pipeline
State event or timer → normalized snapshot → schedule/holiday/occupancy/override resolution → edition intent → ownership and plant arbitration → safety evaluation → final mode/ownership/freshness recheck → equipment adapter → confirmation/audit. Serialize conflicting commands per equipment or shared plant; discard stale intents; deduplicate; bounded retries; distinguish accepted service call from confirmed state. Safety actions outrank comfort and tariff optimisation. Exact priority and safe-state policies require hazard review. Only central gateway may issue ZEAL physical commands; protected FLOW engine cannot bypass gateway. Manufacturer autonomous safety remains independent.
Trace: SAFE-001–006, PR-011, FLOW-002/003, SCH-012.

## ARC-06 — Operating modes and startup
Simulation uses virtual adapters only; monitor reads live state; shadow computes intents without physical writes; active requires explicit commissioning, valid configuration, ownership and safety prerequisites. Default new installations to monitor or simulation; startup waits for required entities, restores persistent state and recomputes current intent rather than replaying stale commands. Active restart policy subject to safety approval. Mode transitions revoke queued commands. If already-active equipment needs safe shutdown, execute validated transition while authorized before entering read-only mode; never issue physical commands from read-only modes. Emergency safety behaviour and independent plant protections require hazard analysis.
Trace: SAFE-001/002/004/007, DHW-012, HEAT-006, PR-009.

## ARC-07 — Scheduling and policy
Timezone-aware wall-clock schedules with explicit DST policy to be specified; persist absolute expiry times for timed overrides. Recompute after restart, time changes or missed transitions. Schedule editor supports timeline/table and cloning. Holiday and occupancy are separate state machines; override scope, expiry and restoration are explicit. Tariff optimisation is subordinate to comfort constraints and safety; stale tariff data uses configured fallback. Existing scheduler reuse requires code review.
Trace: SCH-001–014, HOL-001–010, OVR-001–010, HEAT-003/004.

## ARC-08 — DHW and FLOW safety
DHW adapter observes actual/target temperature and operating modes. Proposed persistent elevated-target lockout (>=60 C, minimum 120 min, continued inhibition while elevated) is not sufficient alone: observe real Vaillant disinfection read-only and establish independent safeguards, holiday catch-up and manufacturer hygiene requirements before activation. FLOW retains dewpoint, emitter isolation, plant shutdown and sensor validity checks; unknown prerequisites inhibit cooling. Licensing failure must not disable safety or leave cooling unsafe; validated shutdown transition required. Protected distribution mechanism deferred.
Trace: DHW-001–015, NFR-002, FLOW-001–005, HOL-003/007/010.

## ARC-09 — Persistence and diagnostics
Versioned HA-managed configuration and separate persistent runtime state for overrides, holidays, ownership and safety lockouts. Atomic/versioned updates, validation, migration and recovery; corrupted safety state inhibits affected control. Separate bounded ZEAL diagnostic store, proposed 30 days/50 MB, age and size rotation, rate limiting, user purge older than X days with preview/confirmation and redacted export. Never purge configuration, safety state or HA recorder. Storage failures visible and must not block safety. Retention limits and crash consistency tests pending.
Trace: PR-009/013/014, LOG-001–008, HOL-008, OVR-009, NFR-005.

## ARC-10 — Verification and migration
Unit tests, virtual house and fault injection, integration tests against HA, UI tests, monitor/shadow comparison and owner-approved live trials. Existing production repositories untouched. Migration imports validated copies; never enable competing controllers. Rollback revokes ZEAL ownership and restores prior controller only after safe handover. Phase 1 uses mock data and no physical gateway access. RTM design links are provisional until approved; test evidence remains empty.
Trace: SAFE-007/008, FLOW-005, HEAT-006, NFR-003/004/006.

## Open decisions
Frontend technology; existing code reuse; supported HA versions; performance and scale targets; authorization model; storage implementation; device capability contract; exact arbitration, DST and override priority; per-device safe states and safety response deadlines; DHW disinfection evidence; FLOW licensing; migration tooling. No safety certification or universal compatibility claimed.

## Revision history
0.1 Initial architecture proposal.
0.2 ARC-01/ARC-02 revised for Core plus separately installable modules (ADR-001, ZEAL-018). ARC-01/ARC-02 revision owner approved 2026-11-28; other sections remain draft.
