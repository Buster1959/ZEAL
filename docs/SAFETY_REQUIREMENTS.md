# ZEAL-005 — Safety Requirements Specification
Version 0.1 | 2026-11-25 | Draft for owner approval
Dependencies: ZEAL-001 FR/NFR, ZEAL-002 architecture, DESIGN_PRINCIPLES. Domestic ZEAL 2.0 scope; extensible without commercial deployment claims.

## Principles
ZEAL supplements manufacturer protections, never replaces them. Edition validation and central gateway provide software defence in depth, not independent certified safety channels. Independent equipment protection is required where loss of HA/ZEAL could create unacceptable risk. No universal safe state or safety certification assumed.

## Candidate detailed requirements
| ID | Requirement | Parent trace |
|---|---|---|
| SFT-001 | Safety and manufacturer constraints take precedence over all comfort, tariff, holiday, occupancy and manual requests. | SAFE-003/005, SCH-012, OVR-010 |
| SFT-002 | All ZEAL physical writes pass central gateway with final mode, ownership, capability, freshness and interlock checks; deny by default. | SAFE-001/002/005 |
| SFT-003 | Simulation, monitor and shadow cannot write physical equipment, including through queued or delayed tasks. | SAFE-001 |
| SFT-004 | Explicit commissioning and validated topology, independent protections and ownership before activation. | SAFE-002, SYS-007 |
| SFT-005 | Define per-equipment safe states and transitions from hazard analysis; do not assume off is universally safe. | SAFE-004 |
| SFT-006 | Validate sensor units, plausibility, freshness and availability; distinguish unknown from valid zero; required data failure inhibits affected unsafe operations. | SAFE-004, DHW-008, FLOW-002 |
| SFT-007 | Detect conflicting external control where possible; uncertain ownership inhibits affected writes; external HA commands cannot universally be blocked. | SAFE-005, DHW-015, HEAT-005 |
| SFT-008 | Bound retries, reject stale intents, verify equipment response where available; failed confirmation is not success. | SAFE-006, DHW-014 |
| SFT-009 | Preserve safety lockouts across restart; invalid persistent safety state inhibits affected operation; recompute rather than replay old commands. | PR-009, DHW-010, SAFE-004 |
| SFT-010 | Loss of HA, network, power, UI or licence must not defeat independent protections; validate plant behaviour and local fail-safe mechanisms before commissioning. | SAFE-003/004, FLOW-004 |
| SFT-011 | Safe handover/shutdown while authorized before entering read-only mode; revoke queued writes; no physical commands in read-only modes. | SAFE-001/007 |
| SFT-012 | Isolate independent equipment failures; propagate inhibition to dependent equipment where required. | PR-010, SYS-006 |
| SFT-013 | Preserve manufacturer DHW hygiene/disinfection; validate actual Vaillant cycle in monitor-only; elevated target lockout alone insufficient; no unvalidated mode changes or hygiene setbacks. | DHW-007–011, NFR-002, HOL-003/010 |
| SFT-014 | Proposed DHW elevated target >=60 C and minimum 120 min persistent inhibition, continue while elevated; thresholds and release criteria require evidence and approval. | DHW-010 |
| SFT-015 | FLOW cooling requires validated dewpoint sensing, emitter isolation, plant shutdown capability and independent protection appropriate to hazards; unknown prerequisites inhibit cooling. | FLOW-002/003 |
| SFT-016 | FLOW sensor failure, condensation risk, stuck emitter or failed isolation invokes validated protective transition; stopping fans alone is insufficient to prevent condensation. | FLOW-002/003, SAFE-004 |
| SFT-017 | Preserve independent UFH floor limits, plant flow requirements, anti-cycle and manufacturer temperature limits; no unsupported direct switching. | SYS-007, SAFE-005 |
| SFT-018 | Holiday and vacancy preserve frost, fabric, condensation and hygiene constraints; no blanket off policy. | HOL-003/007/010 |
| SFT-019 | Active safety faults visible independently of historical logs; purge cannot alter safety state; logging failure cannot block protective action. | LOG-005/006/008 |
| SFT-020 | Safety configuration changes authorized, validated and audited; no comfort override or licence bypass. | NFR-001, SAFE-003, OVR-010 |
| SFT-021 | Fault reset requires validated recovery conditions; acknowledgement alone cannot clear active hazard; manual reset where hazard analysis requires. | SAFE-004/006 |
| SFT-022 | Hazard-specific maximum detection/action/confirmation times and stale-data limits defined and tested before active commissioning; no arbitrary universal timeout. | NFR-006, SAFE-004 |
| SFT-023 | Virtual fault injection and regression tests before live control; owner approval and documented rollback per phase. | FLOW-005, SAFE-007/008 |
| SFT-024 | Record safety decisions, reason, affected equipment and confirmation; distinguish commanded, confirmed and unknown states. | SAFE-006, DHW-013 |
| SFT-025 | Provide operator control-inhibit request with validated safe transition and clear status; not a substitute for physical emergency isolation. | SAFE-001/004/007 |

## Commissioning gates
1. Document equipment, capabilities, ownership and independent protections.
2. Complete hazard register, safe-state matrix, dependency mapping and response deadlines.
3. Pass virtual and fault-injection tests; verify no physical writes in read-only modes.
4. Observe actual equipment in monitor/shadow; validate manufacturer behaviour and external controller handover.
5. Obtain explicit owner approval for limited active trial; rollback available.
6. Record acceptance evidence and unresolved restrictions. No active cooling until all FLOW prerequisites verified.

## Open decisions
DHW disinfection observability and independent safeguards; exact safe states and response times per equipment; sensor freshness limits; FLOW independent protection and loss-of-HA behaviour; restart authorization; fault reset policy; equipment confirmation contracts. Candidate SFT IDs require approval and RTM integration. No implementation authorized.

## Essential service continuity — proposed mandatory commissioning gate
SFT-026: Provide accessible independent local manual heating demand and DHW boost, using manufacturer-approved control paths; no direct forced energisation or safety bypass.
SFT-027: Validate complete heat delivery path including plant, pumps, zone valves and locally adjustable emitters, and independent DHW recovery. If unavailable, block affected active control.
SFT-028: Manual fallback must prevent ZEAL reclaiming control, including stuck software and restart; use independent interlock or manufacturer-supported authority mechanism where necessary. Explicit authorized restoration only after validation.
SFT-029: Provide plain-language printed instructions, accessible labelled controls and occupant demonstration; no phone, internet, HA or technical login required.
SFT-030: Test ZEAL crash, HA shutdown, network loss, stuck output, closed emitters, restart and manual heat/DHW recovery; preserve all independent protections. Power or plant failure requires separate contingency; no guarantee of heat without energy supply.
SFT-031: Identify vulnerable-occupant continuity needs at commissioning without requiring medical data; agree suitable fallback and escalation, including independent backup where necessary. Add loss of essential heating/hot water to hazard register. Proposed requirements pending owner approval and RTM integration.
