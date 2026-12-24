# ZEAL-001-RTM — Requirements Traceability Matrix
Version 0.2 | 2026-11-28 | Draft
Sources: [FR v0.3](FUNCTIONAL_REQUIREMENTS.md), [NFR v0.3](NON_FUNCTIONAL_REQUIREMENTS.md).

The owner agreed to establish the RTM. Individual requirement approval and numerical targets remain subject to explicit review. Each row must link to approved design, implementation, verification evidence and acceptance. Safety-related rows also require hazard references where applicable. Test identifiers are reserved, not evidence of implemented tests.

| Requirement | Type | Requirement summary | Design | Hazard | Implementation | Test ID | Evidence | Status |
|---|---|---|---|---|---|---|---|---|
| PR-001 | FR | Single ZEAL Core installation and unified UI; modules extend the Core UI | ADR-001, ARC-01, MC-007 | TBD | TBD | TC-PR-001 | None | Draft |
| PR-002 | FR | Editions delivered as separately installable modules depending on Core | ADR-001, MC-001–003 | TBD | TBD | TC-PR-002 | None | Draft |
| PR-003 | FR | Install/enable/disable/upgrade/remove modules with safe ownership release | MC-005 | TBD | TBD | TC-PR-003 | None | Draft |
| PR-004 | FR | Only enabled editions in everyday navigation | MC-007 | TBD | TBD | TC-PR-004 | None | Draft |
| PR-006 | FR | Common scheduling engine and visual editor | TBD | TBD | TBD | TC-PR-006 | None | Draft |
| PR-007 | FR | Shared equipment configuration | TBD | TBD | TBD | TC-PR-007 | None | Draft |
| PR-008 | FR | Shared tariff configuration | TBD | TBD | TBD | TC-PR-008 | None | Draft |
| PR-013 | FR | Diagnostics and audit logging | TBD | TBD | TBD | TC-PR-013 | None | Draft |
| PR-014 | FR | Backup, restore and migration | TBD | TBD | TBD | TC-PR-014 | None | Draft |
| SCH-001 | FR | Multiple entities and equipment types | TBD | TBD | TBD | TC-SCH-001 | None | Draft |
| SCH-002 | FR | Multiple changes per day | TBD | TBD | TBD | TC-SCH-002 | None | Draft |
| SCH-003 | FR | Daily, weekday/weekend and individual days | TBD | TBD | TBD | TC-SCH-003 | None | Draft |
| SCH-004 | FR | Seasonal profiles | TBD | TBD | TBD | TC-SCH-004 | None | Draft |
| SCH-005 | FR | Timeline and table editors | TBD | TBD | TBD | TC-SCH-005 | None | Draft |
| SCH-006 | FR | Copy/clone | TBD | TBD | TBD | TC-SCH-006 | None | Draft |
| SCH-007 | FR | Temporary/permanent overrides | TBD | TBD | TBD | TC-SCH-007 | None | Draft |
| SCH-013 | FR | Fixed and variable tariff periods | TBD | TBD | TBD | TC-SCH-013 | None | Draft |
| SCH-014 | FR | Display next transition | TBD | TBD | TBD | TC-SCH-014 | None | Draft |
| DHW-001 | FR | Discover compatible water heaters | TBD | TBD | TBD | TC-DHW-001 | None | Draft |
| DHW-002 | FR | Monitor actual and target cylinder temperature | TBD | TBD | TBD | TC-DHW-002 | None | Draft |
| DHW-003 | FR | Seasonal scheduling | TBD | TBD | TBD | TC-DHW-003 | None | Draft |
| DHW-004 | FR | Prioritise cheap tariff periods | TBD | TBD | TBD | TC-DHW-004 | None | Draft |
| DHW-005 | FR | Configurable manual boost | TBD | TBD | TBD | TC-DHW-005 | None | Draft |
| DHW-006 | FR | Optional demand-led recovery | TBD | TBD | TBD | TC-DHW-006 | None | Draft |
| DHW-010 | FR | Persistent disinfection lockout | TBD | TBD | TBD | TC-DHW-010 | None | Draft |
| DHW-011 | FR | Respect holiday operation | TBD | TBD | TBD | TC-DHW-011 | None | Draft |
| DHW-012 | FR | Monitor-only mode | TBD | TBD | TBD | TC-DHW-012 | None | Draft |
| DHW-013 | FR | Audit commands and reasons | TBD | TBD | TBD | TC-DHW-013 | None | Draft |
| HEAT-001 | FR | Preserve existing room/zone/floor demand control and scheduling. | TBD | TBD | TBD | TC-HEAT-001 | None | Draft |
| HEAT-002 | FR | Support independent room sensors, thermostat capabilities and occupancy setbacks. | TBD | TBD | TBD | TC-HEAT-002 | None | Draft |
| HEAT-003 | FR | Manual/calendar occupancy and guest setpoint persistence during stay. | TBD | TBD | TBD | TC-HEAT-003 | None | Draft |
| HEAT-004 | FR | Quick changes, away and temporary overrides. | TBD | TBD | TBD | TC-HEAT-004 | None | Draft |
| HEAT-005 | FR | Prevent competing setpoint and plant control. | TBD | TBD | TBD | TC-HEAT-005 | None | Draft |
| HEAT-006 | FR | Monitor/shadow/active modes; winter comparison and rollback before transfer. | TBD | TBD | TBD | TC-HEAT-006 | None | Draft |
| FLOW-001 | FR | Protected separately distributed engine, activated by validated licence key; exact mechanism deferred. | ADR-001, MC-010 | TBD | TBD | TC-FLOW-001 | None | Draft |
| FLOW-002 | FR | Preserve independent dewpoint protection, sensor validation, emitter isolation and plant shutdown interlocks. | TBD | TBD | TBD | TC-FLOW-002 | None | Draft |
| FLOW-003 | FR | Shared heating/cooling/DHW arbitration; inhibit cooling if prerequisites not met. | TBD | TBD | TBD | TC-FLOW-003 | None | Draft |
| HOL-001 | FR | Departure and return date/time. | TBD | TBD | TBD | TC-HOL-001 | None | Draft |
| HOL-002 | FR | Per-room/zone holiday setbacks. | TBD | TBD | TBD | TC-HOL-002 | None | Draft |
| HOL-003 | FR | Optional DHW setback/suspension only where hygiene and manufacturer protection are assured. | TBD | TBD | TBD | TC-HOL-003 | None | Draft |
| HOL-004 | FR | Shared return deadline with independent recovery plans. See [DHWM-009](DHW_MODULE_REQUIREMENTS.md#holiday-recovery). | TBD | TBD | TBD | TC-HOL-004 | None | Draft |
| HOL-005 | FR | Extend, shorten or cancel remotely through authorized HA access. | TBD | TBD | TBD | TC-HOL-005 | None | Draft |
| HOL-006 | FR | Restore normal schedules automatically. | TBD | TBD | TBD | TC-HOL-006 | None | Draft |
| HOL-009 | FR | Whole-property or selected-zone holiday. | TBD | TBD | TBD | TC-HOL-009 | None | Draft |
| OVR-001 | FR | Room, zone, floor and property overrides. | TBD | TBD | TBD | TC-OVR-001 | None | Draft |
| OVR-002 | FR | DHW target and boost. | TBD | TBD | TBD | TC-OVR-002 | None | Draft |
| OVR-003 | FR | Configurable timed overrides including 1, 2 and 4 hours. | TBD | TBD | TBD | TC-OVR-003 | None | Draft |
| OVR-004 | FR | Until next scheduled change. | TBD | TBD | TBD | TC-OVR-004 | None | Draft |
| OVR-005 | FR | Permanent until cancelled. | TBD | TBD | TBD | TC-OVR-005 | None | Draft |
| OVR-006 | FR | Display active overrides and expiry. | TBD | TBD | TBD | TC-OVR-006 | None | Draft |
| OVR-007 | FR | Cancel individual/all comfort overrides. | TBD | TBD | TBD | TC-OVR-007 | None | Draft |
| OVR-008 | FR | Detect supported local device changes; distinguish own writes from external changes where possible. | TBD | TBD | TBD | TC-OVR-008 | None | Draft |
| SYS-001 | FR | Support multiple independent heat sources and equipment groups in one property, including ASHP, electric underfloor heating, boilers and supported electric heaters. | TBD | TBD | TBD | TC-SYS-001 | None | Draft |
| SYS-002 | FR | Map rooms/zones to one or more validated sources; distinguish primary, secondary and independent sources. | TBD | TBD | TBD | TC-SYS-002 | None | Draft |
| SYS-003 | FR | Independent schedules, capabilities, operating limits and control ownership per source. | TBD | TBD | TBD | TC-SYS-003 | None | Draft |
| SYS-004 | FR | Support simultaneous independent systems where safe; arbitrate shared or mutually exclusive equipment. | TBD | TBD | TBD | TC-SYS-004 | None | Draft |
| SYS-005 | FR | Associate tariffs, energy meters and fuel types with relevant sources; distinguish measured from estimated consumption. | TBD | TBD | TBD | TC-SYS-005 | None | Draft |
| SYS-008 | FR | Overview and diagnostics show source-specific status, demand and faults. | TBD | TBD | TBD | TC-SYS-008 | None | Draft |
| LOG-003 | FR | User can purge entries older than X days, preview scope and confirm deletion; offer export before purge. | TBD | TBD | TBD | TC-LOG-003 | None | Draft |
| LOG-004 | FR | Distinguish debug, operational, fault and safety audit events; rate-limit repetitive events and default to normal logging. | TBD | TBD | TBD | TC-LOG-004 | None | Draft |
| LOG-006 | FR | Show storage usage, oldest entry and retention settings; report logging failures without blocking safety. | TBD | TBD | TBD | TC-LOG-006 | None | Draft |
| LOG-007 | FR | Export diagnostics with sensitive data redacted; record purge action without retaining deleted content. | TBD | TBD | TBD | TC-LOG-007 | None | Draft |
| UI-001 | FR | Overview, Quick Change, Schedule, Heat, Hot Water, FLOW and Setup; hide irrelevant editions. Separate everyday, advanced and diagnostic controls. | TBD | TBD | TBD | TC-UI-001 | None | Draft |
| UI-002 | FR | Discover equipment, validate capabilities and offer reuse of existing configuration. | TBD | TBD | TBD | TC-UI-002 | None | Draft |
| PR-005 | NFR | Responsive mobile/tablet/desktop | TBD | TBD | TBD | TC-PR-005 | None | Draft |
| PR-009 | NFR | Persistent configuration and restart recovery | TBD | TBD | TBD | TC-PR-009 | None | Draft |
| PR-010 | NFR | Independent module fault handling | MC-004, MC-005 | TBD | TBD | TC-PR-010 | None | Draft |
| PR-011 | NFR | Central equipment control ownership | ARC-05, MC-004, MC-005 | TBD | TBD | TC-PR-011 | None | Draft |
| PR-012 | NFR | No mandatory cloud dependency for normal operation | TBD | TBD | TBD | TC-PR-012 | None | Draft |
| PR-015 | NFR | Compatibility with documented supported HA versions | TBD | TBD | TBD | TC-PR-015 | None | Draft |
| SCH-008 | NFR | Recover missed transitions | TBD | TBD | TBD | TC-SCH-008 | None | Draft |
| SCH-009 | NFR | Daylight-saving handling | TBD | TBD | TBD | TC-SCH-009 | None | Draft |
| SCH-010 | NFR | Device limits and increments | TBD | TBD | TBD | TC-SCH-010 | None | Draft |
| SCH-011 | NFR | Isolate entity failures | TBD | TBD | TBD | TC-SCH-011 | None | Draft |
| SCH-012 | NFR | Safety overrides take precedence | TBD | TBD | TBD | TC-SCH-012 | None | Draft |
| DHW-007 | NFR | Respect device capabilities and limits | TBD | TBD | TBD | TC-DHW-007 | None | Draft |
| DHW-008 | NFR | Suspend writes on invalid required data | TBD | TBD | TBD | TC-DHW-008 | None | Draft |
| DHW-009 | NFR | Protect manufacturer disinfection | TBD | TBD | TBD | TC-DHW-009 | None | Draft |
| DHW-014 | NFR | Safe communication recovery | TBD | TBD | TBD | TC-DHW-014 | None | Draft |
| DHW-015 | NFR | Prevent competing DHW control | TBD | TBD | TBD | TC-DHW-015 | None | Draft |
| FLOW-004 | NFR | Licence or frontend failure must not compromise safety; safe transition on loss of entitlement. | MC-006, MC-010 | TBD | TBD | TC-FLOW-004 | None | Draft |
| FLOW-005 | NFR | Virtual fault-injection testing before live cooling. | TBD | TBD | TBD | TC-FLOW-005 | None | Draft |
| SAFE-001 | NFR | No physical writes in simulation, monitor-only or shadow mode. | TBD | TBD | TBD | TC-SAFE-001 | None | Draft |
| SAFE-002 | NFR | Explicit activation and verified ownership before physical writes. | TBD | TBD | TBD | TC-SAFE-002 | None | Draft |
| SAFE-003 | NFR | Safety interlocks independent of UI and licence. | TBD | TBD | TBD | TC-SAFE-003 | None | Draft |
| SAFE-004 | NFR | Fail safely on unavailable, stale or invalid required data; module-specific safe states to be defined. | TBD | TBD | TBD | TC-SAFE-004 | None | Draft |
| SAFE-005 | NFR | No conflicting commands; plant coordination respects manufacturer controls. | TBD | TBD | TBD | TC-SAFE-005 | None | Draft |
| SAFE-006 | NFR | Record faults and decisions; never claim successful action without evidence. | TBD | TBD | TBD | TC-SAFE-006 | None | Draft |
| SAFE-007 | NFR | Preserve production configurations and documented rollback. | TBD | TBD | TBD | TC-SAFE-007 | None | Draft |
| SAFE-008 | NFR | Requirements traceable to design, hazards, tests and acceptance evidence. | TBD | TBD | TBD | TC-SAFE-008 | None | Draft |
| HOL-007 | NFR | Maintain frost, condensation and equipment protection. | TBD | TBD | TBD | TC-HOL-007 | None | Draft |
| HOL-008 | NFR | Persist across restart. | TBD | TBD | TBD | TC-HOL-008 | None | Draft |
| HOL-010 | NFR | Respect manufacturer holiday and disinfection programmes. | TBD | TBD | TBD | TC-HOL-010 | None | Draft |
| OVR-009 | NFR | Persist across restart. | TBD | TBD | TBD | TC-OVR-009 | None | Draft |
| OVR-010 | NFR | Never bypass safety; explicit holiday override scope and restoration policy. | TBD | TBD | TBD | TC-OVR-010 | None | Draft |
| SYS-006 | NFR | Failure of one independent source must not unnecessarily stop others. | TBD | TBD | TBD | TC-SYS-006 | None | Draft |
| SYS-007 | NFR | Preserve local equipment protections, including UFH floor temperature limits; no unsupported direct switching. | TBD | TBD | TBD | TC-SYS-007 | None | Draft |
| LOG-001 | NFR | Bounded ZEAL-owned diagnostic storage with automatic age and size-based rotation. | TBD | TBD | TBD | TC-LOG-001 | None | Draft |
| LOG-002 | NFR | Proposed default retention 30 days and total cap 50 MB, configurable within safe bounds; validate during design. | TBD | TBD | TBD | TC-LOG-002 | None | Draft |
| LOG-005 | NFR | Retention and deletion must not affect live control state, configuration, safety lockouts or HA recorder data. | TBD | TBD | TBD | TC-LOG-005 | None | Draft |
| LOG-008 | NFR | Critical fault visibility and active safety state remain available independently of historical log retention. | TBD | TBD | TBD | TC-LOG-008 | None | Draft |
| NFR-001 | NFR | Disabled editions cannot issue physical commands; protect installer settings from accidental changes. | TBD | TBD | TBD | TC-NFR-001 | None | Draft |
| NFR-002 | NFR | Validate Vaillant reported disinfection target in read-only real cycle; establish independent safeguards including holiday catch-up. No operating-mode changes until validated. DHW-010 alone is insufficient. | TBD | TBD | TBD | TC-NFR-002 | None | Draft |
| NFR-003 | NFR | Existing production Heat remains unchanged until approved migration; winter shadow comparison and rollback required. | TBD | TBD | TBD | TC-NFR-003 | None | Draft |
| NFR-004 | NFR | No claim of safety certification or universal compatibility. | TBD | TBD | TBD | TC-NFR-004 | None | Draft |
| NFR-005 | NFR | Proposed diagnostic retention 30 days and cap 50 MB; verify age/size rotation and purge isolation. Rate-limit repeated messages (LOG-004); redact exports (LOG-007); logging failures must not block safety (LOG-006). | TBD | TBD | TBD | TC-NFR-005 | None | Draft |
| NFR-006 | NFR | Performance, responsiveness, supported HA versions, recovery times, scale, security/access and resource budgets require measurable acceptance targets before implementation. No unapproved numeric targets assumed. | TBD | TBD | TBD | TC-NFR-006 | None | Draft |
| MC-001 | NFR | Modules packaged as separate HA integrations depending on Core; no copies of Core services | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-001 | None | Approved |
| MC-002 | NFR | Versioned contract; incompatible modules inactive with repair issue and no physical writes | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-002 | None | Approved |
| MC-003 | NFR | Atomic validated module registration manifest | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-003 | None | Approved |
| MC-004 | NFR | Controllers return typed intents only; exception/timeout isolation | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-004 | None | Approved |
| MC-005 | NFR | Core-enforced ownership, operating modes and safe release on disable/uninstall/upgrade/crash | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-005 | None | Approved |
| MC-006 | NFR | Module safety rules enforced by Core independently of module presence and licence | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-006 | None | Approved |
| MC-007 | NFR | Single Core panel; module views loaded only when enabled and compatible | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-007 | None | Approved |
| MC-008 | NFR | Module reason codes and diagnostics in shared bounded store | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-008 | None | Approved |
| MC-009 | NFR | Namespaced versioned module persistence; safety state never deleted by module removal | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-009 | None | Approved |
| MC-010 | NFR | Entitlement affects module controller only; never Core safety | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-010 | None | Approved |
| MC-011 | NFR | Reference test module and contract conformance tests in every module CI | ZEAL-018, ADR-001 | TBD | TBD | TC-MC-011 | None | Approved |
| MC-012 | NFR | Forward demand plans shared via Core for shared-plant coordination | ZEAL-018, ZEAL-019 | TBD | TBD | TC-MC-012 | None | Approved |
| DHWM-001 | FR | Tariff/efficiency-aware DHW charge planning; off-peak preferred, peak avoided | ZEAL-019 | TBD | TBD | TC-DHWM-001 | None | Approved |
| DHWM-002 | FR | Capability-verified forced charge mechanism with confirmation; setpoint alone not assumed | ZEAL-019, ZEAL-014 | TBD | TBD | TC-DHWM-002 | None | Approved |
| DHWM-003 | FR | Daytime comfort floor; effective setpoint = floor + reheat hysteresis | ZEAL-019 | TBD | TBD | TC-DHWM-003 | None | Approved |
| DHWM-004 | FR | Bath/event readiness from volume, mains temperature, pipe loss; ready/at-risk status | ZEAL-019, ZEAL-017 | TBD | TBD | TC-DHWM-004 | None | Approved |
| DHWM-005 | FR | Avoid Heat warm-up/comfort-change windows on shared heat source; Core arbitration and priority order | ZEAL-019, MC-012 | TBD | TBD | TC-DHWM-005 | None | Approved |
| DHWM-006 | FR | Ask about secondary circulation loop; controller programme is not evidence of a pump; guidance text | ZEAL-019 | TBD | TBD | TC-DHWM-006 | None | Approved |
| DHWM-007 | FR | Meteorological or outdoor-temperature seasons, not astronomical only | ZEAL-019 | TBD | TBD | TC-DHWM-007 | None | Approved |
| DHWM-008 | FR | Hygiene cycle off-peak with status/catch-up; TMV confirmation above scald threshold | ZEAL-019, ZEAL-005 | TBD | TBD | TC-DHWM-008 | None | Approved |
| DHWM-009 | FR | Away/holiday link with return reheat | ZEAL-019 | TBD | TBD | TC-DHWM-009 | None | Approved |
| DHWM-010 | NFR | Reconcile on startup/recovery/missed transitions; no stale command replay | ZEAL-019, ZEAL-007 | TBD | TBD | TC-DHWM-010 | None | Approved |
| DHWM-011 | FR | Measured or labelled-estimate DHW energy, cost and efficiency | ZEAL-019 | TBD | TBD | TC-DHWM-011 | None | Approved |
| DHWM-012 | FR | Comfort feedback with approved bounded adjustments | ZEAL-019, ZEAL-017 | TBD | TBD | TC-DHWM-012 | None | Approved |
| DHWM-013 | NFR | Monitor/shadow comparison before active trial | ZEAL-019 | TBD | TBD | TC-DHWM-013 | None | Approved |

## Lifecycle
Draft → Approved → Designed → Implemented → Verified → Accepted. Failed or blocked verification must be recorded and resolved before acceptance. Changes require impact review and regression testing. No requirement may be marked accepted without evidence and owner approval.

## Release gate
All mandatory in-scope requirements accepted; safety hazards reviewed; no unresolved blocking defects; rollback documented. Deferred requirements explicitly recorded. Proposed performance and scalability targets require approval before being baselined.
