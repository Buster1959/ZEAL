# ADR-001 — ZEAL Core and separately installable modules
Version 0.1 | 2026-11-28 | Status: Accepted — owner approved 2026-11-28
Supersedes in part: ZEAL-002 ARC-01 v0.1 (single integration with optional edition controllers); PR-001/PR-002 wording in ZEAL-001-FR v0.3.
Approval covers the architecture decision only. No implementation, migration or physical control authorized by this record.

## Context
ZEAL-002 v0.1 proposed one Home Assistant custom integration containing all editions (Schedule, DHW, Heat, FLOW, later Dry), enabled from within. Owner direction (2026-11-28): a master ZEAL Core containing the main code, with separately installable modules (Heat, DHW, Flow, Dry, …) that end users enable/install and that use ZEAL Core.

Constraints:
- HACS installs one integration per repository; a separately installable module therefore needs its own repository and HA integration domain.
- HA `manifest.json` `dependencies` guarantees load order but HACS does not install dependencies automatically.
- The existing production integration ZEAL-Heat already uses domain `zeal`.
- FLOW is intended to remain in a private repository (FLOW-001).
- Python code distributed to a user's HA installation cannot be technically prevented from calling HA services directly; isolation is by contract, review and test.

## Decision (proposed)
1. **ZEAL Core** — HA integration, domain `zeal`, repository `Buster1959/ZEAL`. Owns all shared services in ARC-02: configuration and module registry, topology, equipment capability registry and adapters, common scheduler engine and editor (including standalone climate scheduling as a Core feature, not a module), overrides, holiday, occupancy, tariffs, the central command gateway with ownership/arbitration, the safety service, persistence, audit/diagnostics, master manual override (SFT-026–031) and the single ZEAL panel shell.
2. **Modules** — separate HA integrations, one repository each, depending on Core:

   | Module | Domain | Repository | Visibility |
   |---|---|---|---|
   | DHW | `zeal_dhw` | ZEAL-DHW | Public |
   | Heat | `zeal_heat` | ZEAL-Heat (refactored) | Public |
   | Flow | `zeal_flow` | ZEAL-Flow | Private; distribution TBD |
   | Dry | `zeal_dry` | TBD | Future |

3. Modules integrate only through the versioned Module Contract (ZEAL-018). Modules publish typed intents; **only Core's gateway issues physical commands** (ARC-05, SFT-002).
4. **Safety interlocks required by a module's equipment are registered with and enforced by Core's safety service**, so that removal, failure, version mismatch or loss of licence of a module cannot leave equipment unsafe (SAFE-003, FLOW-004, SFT-010/011). FLOW's dewpoint, emitter isolation and plant shutdown protections therefore reside in Core.
5. **Naming and migration — Option A.** Core takes domain `zeal`; the current ZEAL-Heat becomes module `zeal_heat`. The live ZEAL-Heat installation is unchanged until the Heat phase, when an approved, tested migration preserves configuration, entity IDs and history where possible, with shadow comparison and rollback (NFR-003, SAFE-007). Core development runs on a separate development HA installation until then.
6. **Licence** — Core and all modules use PolyForm Noncommercial 1.0.0. Consequence: not eligible for the HACS default store; distributed as HACS custom repositories.

## Consequences
Positive
- Users install only the modules they need; smaller per-module code bases.
- Independent module releases and fault isolation (PR-010).
- FLOW can remain private without exposing its source in public repositories.
- Safety does not depend on module presence, version or licence state.

Negative / costs
- Core↔module compatibility must be versioned, tested and documented (contract version matrix).
- Users must install Core before modules; a module without a compatible Core must fail safe and raise an HA repair issue.
- More repositories, CI pipelines and releases to maintain.
- Gateway-only control cannot be technically enforced in Python; mitigated by contract, code review, tests and a CI check for direct service calls in module code.
- A licence key on distributed Python code is a deterrent, not technical protection (FLOW-001 mechanism remains open).
- One planned cutover of the live heating installation at the Heat phase; to be scheduled outside the heating season.

## Alternatives considered
- **Single integration with internal editions (ARC-01 v0.1).** Simplest packaging and versioning; rejected because it ships all module code to every user, cannot keep FLOW private, and does not meet the owner's installable-module direction.
- **Option B: Core under a new domain, Heat keeps `zeal`.** Avoids migration; rejected because the `zeal` name would permanently belong to one module while every other module depends on Core.
- **Scheduler as a separate module.** Rejected: every module needs it (SCHD-001); a separate package adds a dependency with no benefit.

## Effect on delivery order
Unchanged in substance (PROJECT_BASELINE): (1) Core skeleton, module loader and a simulation-only test module to prove the contract; (2) common scheduler and editor in Core; (3) DHW as the first real module; (4) standalone scheduling in Core; (5) Heat module with migration of the live installation; (6) Flow; (7) release. Dry timing to be agreed.

## Open items
Contract version policy and support window; module discovery/installation UX; panel extension mechanism detail; FLOW distribution and licensing; migration tooling and entity-ID preservation method; CI check design for gateway bypass. Owner approval required before ZEAL-002 is baselined at v0.2.
