# ZEAL-020 — Module Interface Specification
Version 0.1 | 2026-11-30 | Owner approved 2026-11-30 (authorizes Core skeleton, contract package, test kit, zeal_sim and panel shell on a development HA only; no physical gateway access)
Detailed interface for ZEAL-018 (MC-001–012). Basis: ADR-001, ZEAL-002, ZEAL-007, ZEAL-014, ZEAL-015, ZEAL-019, and the existing ZEAL-Heat implementation (v0.16.5) where proven patterns are reused. No implementation or physical control authorized.

## IF-001 — Contract package
Core ships `custom_components/zeal/contract/`, the only Core code modules may import:
- `version.py` — `CONTRACT_VERSION = "1.0"`;
- `types.py` — immutable data types below (frozen, slotted dataclasses; timezone-aware datetimes; SI units with explicit unit fields where ambiguous);
- `registry.py` — `async_register_module`, `ModuleHandle`;
- `reasons.py` — reason-code helpers;
- `testing/` — contract test kit (IF-011).
Everything else in Core is private and may change without notice.

## IF-002 — Identifiers
Stable string IDs: module (`dhw`, `heat`, `flow`, `dry`), equipment, plant (shared physical resource, e.g. `plant.ashp_1`), space, group, target. IDs never derive from display names or HA entity IDs (entity bindings live in the equipment registry). Reason codes are dotted, module-prefixed: `dhw.charge.deferred_heat_window`, `core.gateway.ownership_conflict`.

## IF-003 — Registration
```python
handle = await async_register_module(hass, ModuleManifest(
    module_id="dhw", name="Hot Water", version="0.1.0",
    contract_versions=("1.0",),
    capabilities_required=(CapabilityRef("water_heater.target_temperature"), ...),
    capabilities_optional=(...),
    config_schema_version=1, config_migrations={...},
    controller_factory=create_controller,
    safety_rules=(SafetyRuleRef("dhw.elevated_target_lockout", params={...}),),
    views=(ViewDeclaration(...),),
    reason_codes={...},            # code -> plain-English template
    diagnostics_provider=None,     # optional, read-only
))
```
Module `async_setup_entry` waits for Core readiness (`zeal` loads first via manifest dependency); if Core is absent or the contract is incompatible, the module raises an HA repair issue, stays inactive and issues nothing (MC-002). Registration is atomic. `handle.async_unregister(reason)` is called on unload; Core then performs MC-005 safe release.

## IF-004 — Snapshot (Core → controller)
`Snapshot` is immutable and versioned by `revision`:
- `now`, `timezone`, `revision`, `trigger` (timer/state/edit/startup/recovery);
- `mode` — this module's operating mode per target (simulation, monitor, shadow, active);
- `topology` — spaces, groups, plants, source relationships relevant to the module;
- `equipment` — per equipment: capability record (advertised/observed/verified/unknown), availability, `health` (Core-evaluated, incl. Z-Wave node status per ZEAL-Heat 0.16.5), reported state, value age, last gateway outcome (requested/accepted/confirmed/failed/unknown);
- `policy` — resolved schedule state and next transition per target, active overrides with expiry, holiday, occupancy, master manual state;
- `tariff` — current price and forecast windows (estimate flag);
- `environment` — outdoor temperature and forecast where configured;
- `safety` — active lockouts and inhibits affecting the module's targets (read-only);
- `plans` — other modules' demand plans on shared plant (MC-012);
- `config` and `runtime` — this module's namespaced configuration and persisted runtime state.
Modules never receive HA objects, entity registries or other modules' private state.

## IF-005 — Controller
```python
class Controller(Protocol):
    def evaluate(self, snapshot: Snapshot) -> ControllerResult: ...
```
Pure and synchronous; no I/O, no HA calls, no sleeping. Core calls it on schedule transitions, relevant state changes, edits, startup and a module-declared reconciliation interval (DHW proposed 15 min, SCHD-007). Proposed time budget 200 ms per call (NFR-006, to approve); overrun or exception isolates the module for that cycle and is reported (MC-004).
`ControllerResult`:
- `intents` — `Intent(target, action, priority_class, valid_until, reason_codes, correlation_id)`; `action` is typed: `SetTemperature`, `SetMode`, `Demand(on|off)`, `Charge(start|stop, until_temperature)`; `priority_class` ∈ manual, hygiene, comfort_floor, comfort, optimisation (safety is Core-only);
- `plans` — `DemandPlan(plant, windows=[PlanWindow(start, end, kind=required|preferred|protected, priority_class, earliest_start, latest_finish, max_deferral)], reason_codes)` (MC-012);
- `status` — `ModuleStatus(summary, items=[StatusItem(id, label, state=ok|at_risk|fault|unknown, reason_codes)])`, e.g. DHW "Bath ready 17:30";
- `runtime_update` — optional new runtime state, persisted by Core atomically.

## IF-006 — Arbitration and gateway
Core merges intents from all modules per target and plant, applies safety, ownership and priority (ZEAL-019 DHWM-005 order for shared heat sources), checks mode and freshness, deduplicates, then executes through the gateway with capability-aware rounding, bounded retries and confirmation. Outcomes return in the next snapshot. Read-only modes record "would have done" outcomes for shadow comparison (DHWM-013).

## IF-007 — Safety rules
Safety rules are implemented in Core's rule library; modules reference them by ID with parameters (`SafetyRuleRef`). Initial library: `dhw.elevated_target_lockout`, `dhw.max_storage_temperature` (scald cap; reference installation 52 °C without TMV), `heat.ufh_floor_limit`, `flow.dewpoint`, `flow.emitter_isolation`, `flow.plant_shutdown`. Unknown rule IDs fail registration. Rules remain active while equipment they protect is bound, regardless of module state.

## IF-008 — Persistence
Core stores `zeal.core.*`, and per module `zeal.module.<id>.config` and `zeal.module.<id>.runtime`, each versioned with migrations (MC-009). Safety state is Core-owned (`zeal.core.safety`) and is never removed by module uninstall.

## IF-009 — WebSocket API
- Core commands: `zeal/core/<command>` (configuration, modules, equipment, schedules, overrides, holiday, diagnostics, audit).
- Module commands: registered through `handle.register_ws_command(name, schema, handler, permission)` and exposed as `zeal/<module_id>/<name>`. Core enforces authentication and the permission model (admin / standard user with feature grants, as in ZEAL-Heat). Handlers receive validated input and a Core service facade, never raw HA access to equipment.
- ZEAL-Heat's existing `zeal/*` commands remain until the Heat migration, then move to `zeal/heat/*` with a compatibility period.

## IF-010 — Frontend extension
- Technology: native Web Components, no build step, HA theme variables — continuing ZEAL-Heat's proven approach (proposed resolution of the open frontend decision).
- Core panel shell (evolved from ZEAL-Heat's panel): navigation, permission filtering, away/holiday banner, Overview, Quick Change, Schedule, Setup, Equipment Manager, Diagnose framework, master manual override.
- Shared component library from Core (`/zeal_static/core/components.js`): card, status chip, readiness card, timeline/schedule editor (generalised from ZEAL-Heat for typed payloads and without a fixed periods-per-day limit, SCHD-002), quick-action button, Diagnose button, empty/error states.
- Modules serve ES modules from `/zeal_static/<module_id>/` with version query strings and declare `ViewDeclaration(view_id, title, icon, element, placement, permission, order)`; `placement` ∈ tab, overview_card, quick_action, setup_section, equipment_detail. Core loads only enabled, compatible modules' views (MC-007).
- View elements receive `hass`, `zeal` (client scoped to the module: `callWS`, `subscribeStatus`, `openDiagnose`), `narrow` and `route`. Views never call equipment services.

## IF-011 — Contract test kit
`contract.testing` provides `FakeCore`, `SnapshotBuilder`, a virtual clock and assertions used by every module's CI: registration accept/reject by version; controller purity (no HA access; static check for `hass.services` in module code); timeout/exception isolation; intents only; plan conflicts; safe release on unload/upgrade/incompatibility; zero physical writes in read-only modes; view registration and permission filtering (MC-011).

## IF-012 — Reference simulation module
`zeal_sim` (Core repository, test-only): virtual water heater and room, deterministic controller exercising intents, plans, status, views and safety references against virtual equipment only. Proves the contract before DHW.

## IF-013 — UI evolution from ZEAL-Heat (owner guidance 2026-11-30)
Owner direction: preserve the investment in the ZEAL-Heat interface and make improvements the owner would clearly accept; ask first otherwise.
Adopted without further approval (internal or clearly positive): split the single panel file into shell, shared components and module views; generalised schedule editor reused by DHW; consistent cards, status chips and empty/error states; readiness cards; reserved Diagnose buttons (DGN-001); versioned assets; accessibility labels retained.
Navigation — owner decision 2026-11-30 (resolves D1–D3):
- A module switcher sits under the panel header: **Home · Heating · Hot Water** (one chip per installed, enabled module; later Flow, Dry). On narrow screens it is a horizontally scrollable chip row; with only one module installed it is hidden.
- **Home** shows the whole-home Overview: one summary card per loaded module (e.g. Heating demand strip, Hot Water readiness and next charge), each opening that module. Home also holds Core-wide tabs: Overview · Setup (modules, equipment, permissions, tariffs, holiday) and the master manual override.
- Selecting a module replaces the tab row with that module's tabs, for example Heating: Overview · Schedule · Quick Change · Learning · Setup; Hot Water: Status · Schedule · Boost & Bath · Hygiene · Setup.
- Schedules are edited inside each module using the shared Core timeline editor (D3 → per module, same component).
- Selection is reflected in the URL (`/zeal/<module>/<tab>`) so views can be bookmarked and Diagnose links open the right place; the last selection is remembered per browser.
- Modules declare their tabs with `placement=tab` and their Home card with `placement=overview_card`; Core builds the switcher and tab row from the registry.

## Open decisions
Final snapshot field list per module; controller time budget; reconciliation intervals; WebSocket permission granularity. Approval of this specification authorizes implementation of the Core skeleton, contract package, test kit and `zeal_sim` on a development HA installation only; no physical gateway access.

## Revision history
0.1 Initial interface specification.
0.1b Owner approved 2026-11-30.
0.1a Navigation model: module switcher, Home overview, per-module tabs (owner decision).
