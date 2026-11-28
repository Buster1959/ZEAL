# ZEAL — Project baseline
Status: Draft for owner approval | 2026-11-25

## Purpose
One Home Assistant application, ZEAL: a ZEAL Core integration plus separately installable DHW, Heat and FLOW modules, with future Dry. Standalone climate scheduling is part of Core. Proposed structure in [ADR-001](adr/ADR-001-core-and-installable-modules.md) and [ZEAL-018](MODULE_CONTRACT.md); pending owner approval.

## Delivery order and approval gates
1. Unified responsive interface and modular architecture; simulated data only.
2. Common scheduling engine and visual editor; review existing scheduler for reuse.
3. DHW implementation, virtual testing, monitor-only testing and owner approval before live control.
4. Complete setup and integrate standalone climate scheduling; verify migration.
5. Integrate Heat; monitor, shadow and winter live testing with rollback.
6. Integrate FLOW through protected licence-key activation; licensing design deferred.
7. Migration and HACS release. Dry integration scope and timing to be agreed.

## Engineering rules
- Document requirements, design, hazards, tests and acceptance criteria before implementation.
- Owner approval required before each phase proceeds and before physical outputs are enabled.
- Existing production repositories and configurations remain untouched during initial development.
- Modules fail independently; shared plant ownership prevents competing commands.
- Safety interlocks operate independently of frontend and licensing.
- Monitor-only and simulation must never write to physical equipment.
- Record decisions, changes, test evidence, known limitations and rollback procedures in version control.
- Licence: PolyForm Noncommercial 1.0.0 for ZEAL Core and all modules; commercial use requires a separate licence from the owner. Distributed as HACS custom repositories (not eligible for the HACS default store).

## Interface requirements
Home overview; navigation showing enabled editions only; shared setup; quick changes; separate everyday and installer controls; responsive desktop, tablet and mobile layouts. Adding editions should reuse validated equipment configuration where applicable.

## DHW initial requirements
Reproduce existing seasonal profile: 00:01–06:01 48 C; 06:01–16:01 and 19:01–00:01 43 C winter/spring, 40 C summer/autumn; 16:01–19:01 44 C winter/spring, 42 C summer/autumn. Unknown season fallback 41 C standard, 43 C boost. All configurable, not universal safety recommendations.
Monitor actual and target temperature, support tariff windows, manual overrides, restart recovery and audit logging. Proposed elevated target detection at >=60 C with persistent minimum 120-minute write inhibition and continued inhibition while elevated. This is not a validated disinfection interlock: verify reported Vaillant target during a real cycle with writes disabled, establish independent safeguards including holiday catch-up, and confirm manufacturer hygiene requirements before activation. Do not change operating modes until safety is established.

## Required documentation before implementation
- Product requirements and scope
- System architecture and module contracts
- UI navigation and setup specification
- Safety requirements and hazard register
- Scheduling requirements and data model
- Verification and acceptance plan
- Migration and rollback plan
- Architecture decision records and changelog

## Phase 1 acceptance outline
Installable on development HA; enabled editions persist across restart; navigation adapts to enabled editions; mock data clearly labelled; responsive UI; no physical commands; coexistence with existing integrations; documented installation/uninstallation and test results. Detailed criteria require owner approval.

## Open decisions
Heat migration tooling (domain decision proposed in ADR-001); module distribution UX; existing scheduler reuse boundaries; frontend technology; device ownership and arbitration contracts; exact DHW safety interlock; FLOW distribution and licensing. No implementation authorized by this draft alone.
