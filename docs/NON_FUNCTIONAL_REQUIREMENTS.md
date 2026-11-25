# ZEAL-001-NFR — Non-functional Requirements Specification
Version 0.3 | Draft for owner approval

Existing IDs retained for traceability. Companion: [Product scope](PRODUCT_REQUIREMENTS.md). Mixed requirements retain their original ID and are cross-referenced in the companion specification where necessary.

## Platform requirements

| ID | Requirement |
|---|---|
| PR-005 | Responsive mobile/tablet/desktop |
| PR-009 | Persistent configuration and restart recovery |
| PR-010 | Independent module fault handling |
| PR-011 | Central equipment control ownership |
| PR-012 | No mandatory cloud dependency for normal operation |
| PR-015 | Compatibility with documented supported HA versions |

## Scheduling

| ID | Requirement |
|---|---|
| SCH-008 | Recover missed transitions |
| SCH-009 | Daylight-saving handling |
| SCH-010 | Device limits and increments |
| SCH-011 | Isolate entity failures |
| SCH-012 | Safety overrides take precedence |

## DHW

| ID | Requirement |
|---|---|
| DHW-007 | Respect device capabilities and limits |
| DHW-008 | Suspend writes on invalid required data |
| DHW-009 | Protect manufacturer disinfection |
| DHW-014 | Safe communication recovery |
| DHW-015 | Prevent competing DHW control |

## FLOW

| ID | Requirement |
|---|---|
| FLOW-004 | Licence or frontend failure must not compromise safety; safe transition on loss of entitlement. |
| FLOW-005 | Virtual fault-injection testing before live cooling. |

## Safety and quality

| ID | Requirement |
|---|---|
| SAFE-001 | No physical writes in simulation, monitor-only or shadow mode. |
| SAFE-002 | Explicit activation and verified ownership before physical writes. |
| SAFE-003 | Safety interlocks independent of UI and licence. |
| SAFE-004 | Fail safely on unavailable, stale or invalid required data; module-specific safe states to be defined. |
| SAFE-005 | No conflicting commands; plant coordination respects manufacturer controls. |
| SAFE-006 | Record faults and decisions; never claim successful action without evidence. |
| SAFE-007 | Preserve production configurations and documented rollback. |
| SAFE-008 | Requirements traceable to design, hazards, tests and acceptance evidence. |

## Holiday mode

| ID | Requirement |
|---|---|
| HOL-007 | Maintain frost, condensation and equipment protection. |
| HOL-008 | Persist across restart. |
| HOL-010 | Respect manufacturer holiday and disinfection programmes. |

## Manual overrides

| ID | Requirement |
|---|---|
| OVR-009 | Persist across restart. |
| OVR-010 | Never bypass safety; explicit holiday override scope and restoration policy. |

## Multiple energy and equipment systems

| ID | Requirement |
|---|---|
| SYS-006 | Failure of one independent source must not unnecessarily stop others. |
| SYS-007 | Preserve local equipment protections, including UFH floor temperature limits; no unsupported direct switching. |

## Diagnostic storage and retention

| ID | Requirement |
|---|---|
| LOG-001 | Bounded ZEAL-owned diagnostic storage with automatic age and size-based rotation. |
| LOG-002 | Proposed default retention 30 days and total cap 50 MB, configurable within safe bounds; validate during design. |
| LOG-005 | Retention and deletion must not affect live control state, configuration, safety lockouts or HA recorder data. |
| LOG-008 | Critical fault visibility and active safety state remain available independently of historical log retention. |

## Supplemental quality and verification constraints
- NFR-001: Disabled editions cannot issue physical commands; protect installer settings from accidental changes.
- NFR-002: Validate Vaillant reported disinfection target in read-only real cycle; establish independent safeguards including holiday catch-up. No operating-mode changes until validated. DHW-010 alone is insufficient.
- NFR-003: Existing production Heat remains unchanged until approved migration; winter shadow comparison and rollback required.
- NFR-004: No claim of safety certification or universal compatibility.
- NFR-005: Proposed diagnostic retention 30 days and cap 50 MB; verify age/size rotation and purge isolation. Rate-limit repeated messages (LOG-004); redact exports (LOG-007); logging failures must not block safety (LOG-006).
- NFR-006: Performance, responsiveness, supported HA versions, recovery times, scale, security/access and resource budgets require measurable acceptance targets before implementation. No unapproved numeric targets assumed.
- Cross-reference functional FLOW-002/003, DHW-010, OVR-008 and SYS-003/004 for safety-related behaviours.
