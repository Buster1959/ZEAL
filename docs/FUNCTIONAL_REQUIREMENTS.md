# ZEAL-001-FR — Functional Requirements Specification
Version 0.3 | Draft for owner approval

Existing IDs retained for traceability. Companion: [Product scope](PRODUCT_REQUIREMENTS.md). Mixed requirements retain their original ID and are cross-referenced in the companion specification where necessary.

## Platform requirements

| ID | Requirement |
|---|---|
| PR-001 | Single ZEAL Core installation and unified UI; modules extend the Core UI (ADR-001) |
| PR-002 | Editions delivered as separately installable modules that depend on ZEAL Core (ADR-001, ZEAL-018) |
| PR-003 | Install, enable, disable, upgrade or remove modules after installation with safe ownership release (MC-005) |
| PR-004 | Only enabled editions in everyday navigation |
| PR-006 | Common scheduling engine and visual editor |
| PR-007 | Shared equipment configuration |
| PR-008 | Shared tariff configuration |
| PR-013 | Diagnostics and audit logging |
| PR-014 | Backup, restore and migration |

## Scheduling

| ID | Requirement |
|---|---|
| SCH-001 | Multiple entities and equipment types |
| SCH-002 | Multiple changes per day |
| SCH-003 | Daily, weekday/weekend and individual days |
| SCH-004 | Seasonal profiles |
| SCH-005 | Timeline and table editors |
| SCH-006 | Copy/clone |
| SCH-007 | Temporary/permanent overrides |
| SCH-013 | Fixed and variable tariff periods |
| SCH-014 | Display next transition |

## DHW

| ID | Requirement |
|---|---|
| DHW-001 | Discover compatible water heaters |
| DHW-002 | Monitor actual and target cylinder temperature |
| DHW-003 | Seasonal scheduling |
| DHW-004 | Prioritise cheap tariff periods |
| DHW-005 | Configurable manual boost |
| DHW-006 | Optional demand-led recovery |
| DHW-010 | Persistent disinfection lockout |
| DHW-011 | Respect holiday operation |
| DHW-012 | Monitor-only mode |
| DHW-013 | Audit commands and reasons |

## Heat

| ID | Requirement |
|---|---|
| HEAT-001 | Preserve existing room/zone/floor demand control and scheduling. |
| HEAT-002 | Support independent room sensors, thermostat capabilities and occupancy setbacks. |
| HEAT-003 | Manual/calendar occupancy and guest setpoint persistence during stay. |
| HEAT-004 | Quick changes, away and temporary overrides. |
| HEAT-005 | Prevent competing setpoint and plant control. |
| HEAT-006 | Monitor/shadow/active modes; winter comparison and rollback before transfer. |

## FLOW

| ID | Requirement |
|---|---|
| FLOW-001 | Protected separately distributed engine, activated by validated licence key; exact mechanism deferred. |
| FLOW-002 | Preserve independent dewpoint protection, sensor validation, emitter isolation and plant shutdown interlocks. |
| FLOW-003 | Shared heating/cooling/DHW arbitration; inhibit cooling if prerequisites not met. |

## Holiday mode

| ID | Requirement |
|---|---|
| HOL-001 | Departure and return date/time. |
| HOL-002 | Per-room/zone holiday setbacks. |
| HOL-003 | Optional DHW setback/suspension only where hygiene and manufacturer protection are assured. |
| HOL-004 | Core supplies one ready-by time for heating and DHW. Each module plans its own recovery. See [DHW holiday recovery](DHW_MODULE_REQUIREMENTS.md#holiday-recovery). |
| HOL-005 | Extend, shorten or cancel remotely through authorized HA access. |
| HOL-006 | Restore normal schedules automatically. |
| HOL-009 | Whole-property or selected-zone holiday. |

## Manual overrides

| ID | Requirement |
|---|---|
| OVR-001 | Room, zone, floor and property overrides. |
| OVR-002 | DHW target and boost. |
| OVR-003 | Configurable timed overrides including 1, 2 and 4 hours. |
| OVR-004 | Until next scheduled change. |
| OVR-005 | Permanent until cancelled. |
| OVR-006 | Display active overrides and expiry. |
| OVR-007 | Cancel individual/all comfort overrides. |
| OVR-008 | Detect supported local device changes; distinguish own writes from external changes where possible. |

## Multiple energy and equipment systems

| ID | Requirement |
|---|---|
| SYS-001 | Support multiple independent heat sources and equipment groups in one property, including ASHP, electric underfloor heating, boilers and supported electric heaters. |
| SYS-002 | Map rooms/zones to one or more validated sources; distinguish primary, secondary and independent sources. |
| SYS-003 | Independent schedules, capabilities, operating limits and control ownership per source. |
| SYS-004 | Support simultaneous independent systems where safe; arbitrate shared or mutually exclusive equipment. |
| SYS-005 | Associate tariffs, energy meters and fuel types with relevant sources; distinguish measured from estimated consumption. |
| SYS-008 | Overview and diagnostics show source-specific status, demand and faults. |

## Diagnostic storage and retention

| ID | Requirement |
|---|---|
| LOG-003 | User can purge entries older than X days, preview scope and confirm deletion; offer export before purge. |
| LOG-004 | Distinguish debug, operational, fault and safety audit events; rate-limit repetitive events and default to normal logging. |
| LOG-006 | Show storage usage, oldest entry and retention settings; report logging failures without blocking safety. |
| LOG-007 | Export diagnostics with sensitive data redacted; record purge action without retaining deleted content. |

## Supplemental functional requirements
- UI-001: Overview, Quick Change, Schedule, Heat, Hot Water, FLOW and Setup; hide irrelevant editions. Separate everyday, advanced and diagnostic controls.
- UI-002: Discover equipment, validate capabilities and offer reuse of existing configuration.
- DHW reference profile: 00:01–06:01 48 C; standard 43 C winter/spring, 40 C summer/autumn; evening 16:01–19:01 44 C winter/spring, 42 C summer/autumn; fallback standard 41 C, boost 43 C. Configurable reference only, not hygiene guidance.
- DHW-010: proposed >=60 C reported target initiates persistent minimum 120-minute write lockout; continue inhibition while elevated. Subject to NFR safety validation.
- Cross-reference NFR LOG-001/002/005/008 for storage and safety constraints, SAFE-001/002 for operating modes.
