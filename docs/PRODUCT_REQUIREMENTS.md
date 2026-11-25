# ZEAL-001 — Product Requirements Specification
Version 0.2 | 2026-11-25 | Draft for owner approval

## 1. Vision
Unified modular local Home Assistant energy and climate management: comfort, energy cost reduction, equipment/property protection and accessible household operation. Renewable energy optimisation is a future capability, not a Phase 1 dependency.

## 2. Product structure
ZEAL is the product; ZEAL-Core is the development repository. Selectable editions: Schedule (standalone climate scheduling), DHW, Heat, FLOW (protected); Dry is a future extension. Shared scheduling, tariffs, equipment, safety, diagnostics and configuration.

## 3. Platform requirements
| ID | Requirement |
|---|---|
| PR-001 | Single installation and UI |
| PR-002 | Individually selectable editions |
| PR-003 | Add/remove editions after installation with safe ownership release |
| PR-004 | Only enabled editions in everyday navigation |
| PR-005 | Responsive mobile/tablet/desktop |
| PR-006 | Common scheduling engine and visual editor |
| PR-007 | Shared equipment configuration |
| PR-008 | Shared tariff configuration |
| PR-009 | Persistent configuration and restart recovery |
| PR-010 | Independent module fault handling |
| PR-011 | Central equipment control ownership |
| PR-012 | No mandatory cloud dependency for normal operation |
| PR-013 | Diagnostics and audit logging |
| PR-014 | Backup, restore and migration |
| PR-015 | Compatibility with documented supported HA versions |

## 4. UI
Overview, Quick Change, Schedule, Heat, Hot Water, FLOW and Setup; hide irrelevant editions. Everyday controls separate from advanced configuration and engineering diagnostics. Safety-critical configuration protected from accidental changes. Setup discovers equipment, validates capabilities and offers reuse of existing configuration. Disabled modules cannot issue commands.

## 5. Scheduling
| ID | Requirement |
|---|---|
| SCH-001 | Multiple entities and equipment types |
| SCH-002 | Multiple changes per day |
| SCH-003 | Daily, weekday/weekend and individual days |
| SCH-004 | Seasonal profiles |
| SCH-005 | Timeline and table editors |
| SCH-006 | Copy/clone |
| SCH-007 | Temporary/permanent overrides |
| SCH-008 | Recover missed transitions |
| SCH-009 | Daylight-saving handling |
| SCH-010 | Device limits and increments |
| SCH-011 | Isolate entity failures |
| SCH-012 | Safety overrides take precedence |
| SCH-013 | Fixed and variable tariff periods |
| SCH-014 | Display next transition |
Review existing Visual Climate Scheduler for reuse; scheduler available without standalone Schedule edition.

## 6. DHW
| ID | Requirement |
|---|---|
| DHW-001 | Discover compatible water heaters |
| DHW-002 | Monitor actual and target cylinder temperature |
| DHW-003 | Seasonal scheduling |
| DHW-004 | Prioritise cheap tariff periods |
| DHW-005 | Configurable manual boost |
| DHW-006 | Optional demand-led recovery |
| DHW-007 | Respect device capabilities and limits |
| DHW-008 | Suspend writes on invalid required data |
| DHW-009 | Protect manufacturer disinfection |
| DHW-010 | Persistent disinfection lockout |
| DHW-011 | Respect holiday operation |
| DHW-012 | Monitor-only mode |
| DHW-013 | Audit commands and reasons |
| DHW-014 | Safe communication recovery |
| DHW-015 | Prevent competing DHW control |

Reference profile (not universal hygiene recommendations): 00:01–06:01 48 C; 06:01–16:01 and 19:01–00:01 winter/spring 43 C, summer/autumn 40 C; 16:01–19:01 winter/spring 44 C, summer/autumn 42 C. Unknown season fallback 41 C standard, 43 C boost. Proposed >=60 C reported target triggers persistent minimum 120-minute write lockout; continue inhibiting while elevated. Validate reported target during real disinfection with writes disabled; establish independent safeguards and holiday catch-up handling before approval. Never assume target detection alone is sufficient. No operating-mode changes until validated.

## 7. Heat
HEAT-001 Preserve existing room/zone/floor demand control and scheduling.
HEAT-002 Support independent room sensors, thermostat capabilities and occupancy setbacks.
HEAT-003 Manual/calendar occupancy and guest setpoint persistence during stay.
HEAT-004 Quick changes, away and temporary overrides.
HEAT-005 Prevent competing setpoint and plant control.
HEAT-006 Monitor/shadow/active modes; winter comparison and rollback before transfer.
Existing production Heat remains unchanged until approved migration.

## 8. FLOW
FLOW-001 Protected separately distributed engine, activated by validated licence key; exact mechanism deferred.
FLOW-002 Preserve independent dewpoint protection, sensor validation, emitter isolation and plant shutdown interlocks.
FLOW-003 Shared heating/cooling/DHW arbitration; inhibit cooling if prerequisites not met.
FLOW-004 Licence or frontend failure must not compromise safety; safe transition on loss of entitlement.
FLOW-005 Virtual fault-injection testing before live cooling.
Dry integration deferred; reserve extensible module contract.

## 9. Safety and quality
SAFE-001 No physical writes in simulation, monitor-only or shadow mode.
SAFE-002 Explicit activation and verified ownership before physical writes.
SAFE-003 Safety interlocks independent of UI and licence.
SAFE-004 Fail safely on unavailable, stale or invalid required data; module-specific safe states to be defined.
SAFE-005 No conflicting commands; plant coordination respects manufacturer controls.
SAFE-006 Record faults and decisions; never claim successful action without evidence.
SAFE-007 Preserve production configurations and documented rollback.
SAFE-008 Requirements traceable to design, hazards, tests and acceptance evidence.
No claim of safety certification or universal device compatibility.

## 10. Delivery and scope
1. Interface and modular foundation, simulated only.
2. Common scheduler and visual editor.
3. DHW development and virtual/monitor/live testing with approval.
4. Complete setup and standalone Schedule integration.
5. Heat integration and live winter testing after shadow comparison.
6. FLOW protected activation and safety validation.
7. Migration and HACS release. Dry later, timing to agree.
Each phase requires approved requirements/design, hazard review, test criteria and owner approval before progression. Initial release is development-only, no physical outputs. Existing repositories remain untouched.

## 11. Open decisions
Integration domain and migration, supported HA versions, licence/packaging, tariff provider interfaces, precise schedule limits, device ownership contracts, DHW disinfection evidence and safeguards, FLOW licensing, Dry timing. Advanced access enforcement and external automation detection require design review. All requirements are draft until owner approval.


## 12. Holiday mode
HOL-001 Departure and return date/time.
HOL-002 Per-room/zone holiday setbacks.
HOL-003 Optional DHW setback/suspension only where hygiene and manufacturer protection are assured.
HOL-004 Configurable preheat before return.
HOL-005 Extend, shorten or cancel remotely through authorized HA access.
HOL-006 Restore normal schedules automatically.
HOL-007 Maintain frost, condensation and equipment protection.
HOL-008 Persist across restart.
HOL-009 Whole-property or selected-zone holiday.
HOL-010 Respect manufacturer holiday and disinfection programmes.

## 13. Manual overrides
OVR-001 Room, zone, floor and property overrides.
OVR-002 DHW target and boost.
OVR-003 Configurable timed overrides including 1, 2 and 4 hours.
OVR-004 Until next scheduled change.
OVR-005 Permanent until cancelled.
OVR-006 Display active overrides and expiry.
OVR-007 Cancel individual/all comfort overrides.
OVR-008 Detect supported local device changes; distinguish own writes from external changes where possible.
OVR-009 Persist across restart.
OVR-010 Never bypass safety; explicit holiday override scope and restoration policy.

## 14. Multiple energy and equipment systems
SYS-001 Support multiple independent heat sources and equipment groups in one property, including ASHP, electric underfloor heating, boilers and supported electric heaters.
SYS-002 Map rooms/zones to one or more validated sources; distinguish primary, secondary and independent sources.
SYS-003 Independent schedules, capabilities, operating limits and control ownership per source.
SYS-004 Support simultaneous independent systems where safe; arbitrate shared or mutually exclusive equipment.
SYS-005 Associate tariffs, energy meters and fuel types with relevant sources; distinguish measured from estimated consumption.
SYS-006 Failure of one independent source must not unnecessarily stop others.
SYS-007 Preserve local equipment protections, including UFH floor temperature limits; no unsupported direct switching.
SYS-008 Overview and diagnostics show source-specific status, demand and faults.

## 15. Diagnostic storage and retention
LOG-001 Bounded ZEAL-owned diagnostic storage with automatic age and size-based rotation.
LOG-002 Proposed default retention 30 days and total cap 50 MB, configurable within safe bounds; validate during design.
LOG-003 User can purge entries older than X days, preview scope and confirm deletion; offer export before purge.
LOG-004 Distinguish debug, operational, fault and safety audit events; rate-limit repetitive events and default to normal logging.
LOG-005 Retention and deletion must not affect live control state, configuration, safety lockouts or HA recorder data.
LOG-006 Show storage usage, oldest entry and retention settings; report logging failures without blocking safety.
LOG-007 Export diagnostics with sensitive data redacted; record purge action without retaining deleted content.
LOG-008 Critical fault visibility and active safety state remain available independently of historical log retention.

## Revision history
0.1 Initial draft.
0.2 Added holiday mode, manual overrides, multiple independent energy systems and bounded diagnostic retention. Defaults and detailed arbitration remain proposals for approval.
