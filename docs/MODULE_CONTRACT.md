# ZEAL-018 — Module Contract Specification
Version 0.1 | 2026-11-28 | Owner approved 2026-11-28; API signatures and open decisions remain to be specified
Basis: ADR-001, ZEAL-002, ZEAL-005, ZEAL-007, ZEAL-014, ZEAL-015. Defines how separately installed modules (DHW, Heat, Flow, Dry) integrate with ZEAL Core. No implementation or physical control authorized.

## MC-001 — Packaging
Each module is a separate HA custom integration (`zeal_<module>`) in its own repository, declaring `"dependencies": ["zeal"]` in `manifest.json`. A module contains no copy of Core services. Core never imports module code; modules import only the published Core contract package (`custom_components.zeal.contract`).

## MC-002 — Contract versioning
Core publishes a contract version `MAJOR.MINOR`. A module declares the contract versions it supports. Same MAJOR and module MINOR ≤ Core MINOR is compatible; otherwise Core refuses registration, the module stays inactive with no physical writes, and an HA repair issue explains the required Core or module version. Breaking changes increment MAJOR and require a documented migration. Supported version window to be agreed.

## MC-003 — Registration
On setup the module calls a single Core registration function with a manifest:
- stable module ID, display name, version and supported contract versions;
- required and optional equipment capabilities (ZEAL-014 terms);
- configuration schema and migration steps for module-owned settings;
- controller factory (MC-004);
- safety rule declarations (MC-006);
- panel views (MC-007);
- reason codes and diagnostic providers (MC-008).
Registration is validated and atomic; a failed registration leaves no partial state. Core lists registered, inactive and incompatible modules in Setup.

## MC-004 — Controller interface
A controller receives immutable state snapshots (equipment, schedule/override/holiday/occupancy resolution, tariffs, safety status) and returns typed intents with target, desired state, reason codes, priority class and validity period. Controllers must not call HA services, write equipment, mutate Core state or block the event loop. Core serialises, deduplicates, arbitrates and passes intents through the gateway (ARC-05). Controller exceptions or timeouts isolate that module: its intents are discarded and the fault is reported; other modules continue (PR-010, SYS-006).

## MC-005 — Ownership and lifecycle
Equipment ownership is claimed through Core and validated against topology and other modules (PR-011, SAFE-005). Operating modes (simulation, monitor, shadow, active) are enforced by Core per module and per equipment (ARC-06, SFT-003). Disable, uninstall, upgrade, incompatibility or crash: Core cancels pending intents, executes the validated safe transition while still authorized, releases ownership and records the event (PR-003, SFT-011). Module removal must not leave equipment in a module-specific state without Core-held protection.

## MC-006 — Safety rules
Modules declare the safety rules their equipment requires (for example DHW disinfection inhibition, FLOW dewpoint, emitter isolation and plant shutdown). Rules are implemented and enforced in Core's safety service, evaluated independently of module presence, licence state and UI (SAFE-003, FLOW-004, SFT-010). A module may add constraints but cannot weaken or bypass Core or manufacturer protections. Safety rules without validated evidence inhibit the affected control.

## MC-007 — User interface
Core provides one ZEAL panel. Modules contribute navigation entries and views as versioned frontend modules served from the module's own static path and loaded by the Core panel. Only enabled, compatible modules appear in everyday navigation (PR-004). Module views use Core's authenticated API; frontend code never issues equipment service calls (ARC-01). Core retains the Overview, Quick Change, Schedule editor, master manual override, Setup, Equipment Manager and Diagnose framework.

## MC-008 — Diagnostics and audit
Modules register reason codes and optional diagnostic providers; Core records decisions, gateway outcomes and faults with module attribution in the shared bounded store (LOG-001–008, DGN-006). Contextual Diagnose (ZEAL-015) traces through module intents and Core arbitration/safety decisions.

## MC-009 — Persistence
Core stores module configuration and runtime state in namespaced, versioned stores with migration support. Uninstalling a module retains its configuration for re-installation until the user explicitly removes it; safety state is never deleted by module removal (SFT-009, SFT-019).

## MC-010 — Licensing and private modules
The contract makes no assumption that a module is open source. Entitlement checks (FLOW-001) may enable or disable a module's controller only; loss of entitlement triggers MC-005 safe transition and never disables Core safety rules. Licence-key protection of distributed Python is a deterrent, not technical protection.

## MC-011 — Conformance and verification
Provide a reference simulation-only test module and a contract test kit that every module runs in CI. Tests: registration accept/reject by version; missing Core; controller exception and timeout isolation; intents only via gateway (static check for direct HA service calls in module code); ownership conflict; disable/uninstall/upgrade safe release; incompatible upgrade; module crash during active mode; licence loss; zero physical writes in read-only modes; panel shows only enabled modules.

## MC-012 — Forward demand plans (proposed 2026-11-30, draft pending owner approval)
Modules may publish forward demand plans for shared plant: time windows, required outcome, priority class, flexibility (earliest start, latest finish, maximum deferral) and reason codes. Core shares plans with other modules through snapshots and resolves conflicts on shared plant before execution, so modules can schedule around each other (e.g. DHW charges avoid Heat warm-up and comfort-change windows on a shared heat pump). Plans are advisory inputs to arbitration; safety and hygiene priorities are unchanged. Origin: ZEAL-019 DHWM-005.

## Open decisions
Exact API signatures and snapshot schema; version support window; frontend extension mechanism and build tooling; performance budget per controller cycle; installation UX for adding modules; FLOW distribution. RTM entries MC-001–MC-011 reserved; test IDs reserved, no evidence.
