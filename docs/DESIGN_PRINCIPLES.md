# ZEAL — Core Design Principles
Version 0.5 · 24 December 2026

**Install Core once. Choose only the services the building needs.** A household using just hot water should never have to set up a heating zone, a radiator fan or a room schedule.

![ZEAL architecture](https://github.com/Buster1959/ZEAL/raw/feat/core-skeleton/docs/ZEAL_ARCHITECTURE.svg)

[System matrix and trial evidence](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/SYSTEM_MATRIX.md) · [Module contract](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/MODULE_INTERFACE.md) · [Scheduler specification](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/SCHEDULING_ENGINE.md)

## What exists today

Core supports virtual equipment and observation. The DHW learner is in a read-only trial. The existing production automation retains control. Automatic module downloads, physical handover and adaptive holiday recovery are design proposals. The matrix records the deployment evidence.

## 1. Proposed ZEAL architecture

![ZEAL Core schedules HEAT, DHW, FLOW and DRY through one safety gateway](https://raw.githubusercontent.com/Buster1959/ZEAL/feat/core-skeleton/docs/ZEAL_PROPOSED.png)

[Open full size](https://raw.githubusercontent.com/Buster1959/ZEAL/feat/core-skeleton/docs/ZEAL_PROPOSED.png) · [Editable Draw.io source](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/ZEAL_PROPOSED.drawio)

Follow one column from the shared scheduler through an optional module to the safety gateway. Blue arrows carry schedules to modules. Green arrows carry equipment requests back to Core. Manual overrides also pass through the gateway. Physical control remains disabled.

### Division of responsibilities

Core decides when a schedule applies and which requests can proceed. Each module decides what its equipment needs.

| Shared Core service | Module responsibility |
|---|---|
| Scheduler, time zones, holiday dates and override expiry | HEAT supplies room targets. DHW supplies water targets. FLOW supplies supported operating modes. |
| Tariffs and a common return deadline | Each module estimates when to start and requests the energy it needs. |
| Occupancy and shared spaces | HEAT applies zone setbacks. Other modules consume only relevant events. |
| Shared notification delivery and preferences | Each module explains the event, its urgency and the action the user can take. |
| Approved package catalogue, compatibility checks and installation state | Each module declares dependencies, supplies a setup wizard and reports readiness. |
| Shared learning services as they mature | Each module interprets its own measurements and reports confidence. |
| Equipment ownership, competing demands and safety checks | Modules submit requests with reasons. Only an authorised gateway may act. |
| Module registration, storage boundaries and diagnostics | Each module supplies its setup, migrations and supported capabilities. |

**Example — returning at 16:00.** Enter the holiday once. DHW should consider the last cheaper overnight window and forecast cooling until arrival. HEAT should use room recovery times. Core should resolve competing requests for the same heat pump. A change of return time invalidates both old plans.

## Required interface for every ZEAL module

Keep **Home** and every installed, enabled module visible in the header, even when only one module is enabled. Selecting a heading sets the context for the pages below. Disabled modules remain available to administrators in Home → Setup.

| Context | Responsibilities |
|---|---|
| Home | Whole-site overview, holidays away, shared tariffs, module management and the decision log |
| Selected module | Overview, Schedule, Overrides, Learning, Diagnostics and Setup, where supported and permitted |
| Core | Common editor, calendar, time handling, validation, storage and permissions |
| Module | Human-readable target labels, supported units, bounds, actions and explanations |

**DHW example.** Choose DHW → Schedule to see the local weekday and a 24-hour timeline with start, end, requested temperature and source. If Wednesday's last entry was 42 °C and Thursday's first change is at 06:00, show 42 °C from midnight to 06:00 and identify Wednesday as the source. If the week is empty, explain that no weekly settings exist. Never substitute an example timetable or the production reference for the user's week.

Show allowed limits beside the field being edited. Keep saved, inactive and unsaved profiles distinct. Keep errors beside Save and retain the draft after a failed save. Provide a readable table alongside colour. Show only controls supported by the selected module. A temperature change does not by itself request a boost.

DHW → Overrides contains guest boost and temporary selections. Home → Holidays holds the shared Away calendar. Learning and Diagnostics show observation and comparison separately from the virtual cylinder. Production retains control during the shadow trial.

## 2. One scheduler

Retain the useful behaviours from [Visual Climate Scheduler](https://github.com/Buster1959/HA-Visual-Climate-Scheduler) and [ZEAL-Heat](https://github.com/Buster1959/ZEAL-Heat). Share the editor and time calculations. Let each module validate its values and units.

- Support individual days, weekdays, weekends, copy and clone, and carry the last applicable target across midnight and empty days.
- Keep a simple initial editor without hard-coding a four-period ceiling into storage. Offer only supported time slots. Show the effective start time for Start now.
- Preserve two-hour, four-hour and next-change overrides. On expiry, recalculate the current target. Show validation failures beside Save and retain unsaved edits.
- Distinguish a day at home from a holiday away. A public holiday can use a weekend profile without overwriting Mondays.
- Test restarts, clock changes, simultaneous edits and unavailable equipment. A fault in one room must not stop other rooms.

## 3. Choosing modules — proposed administrator experience

| Module | Example state | Available action |
|---|---|---|
| Core | Required | Configure shared services |
| HEAT | Available | Enable and open setup |
| DHW | Installed | Configure or disable |
| FLOW | Incompatible | Show required Core version and dependencies |

A checkbox expresses intent. Show installation, restart, setup, running and failure states separately. Check permissions on the server. Verify the approved release, integrity and compatibility before installation. Never accept arbitrary download URLs. Ask before restarting Home Assistant and resume setup afterwards. Failed setup must leave existing services intact. Installing a module never grants physical control automatically.

## 4. Installing a module

**Proposed workflow · example using HEAT.** An administrator ticks HEAT on the Modules page. Core checks for an existing installation before downloading anything. The same process applies to DHW, FLOW and DRY.

```mermaid
flowchart TD
    A["Enable HEAT"] --> B{"Compatible and dependencies met?"}
    B -->|No| X["Explain the issue beside Enable and offer a retry"]
    B -->|Yes| C{"Compatible module already installed?"}
    C -->|Yes| R["Register module with Core"]
    C -->|No| D["Download approved release"]
    D --> E{"Package integrity verified?"}
    E -->|No| X
    E -->|Yes| F["Install module files"]
    F --> G{"Home Assistant restart required?"}
    G -->|No| R
    G -->|Yes| H["Save progress and request restart approval"]
    H -->|Later| P["Show restart pending"]
    P -->|Resume| H
    H -->|Approved| I["Restart and resume installation"]
    I --> R
    R --> J["Open HEAT setup wizard automatically"]
    J --> K{"Configuration valid?"}
    K -->|No| L["Keep entries and show errors beside Save"]
    L --> J
    K -->|Yes| M["Ready for use"]
    style M fill:#dcfce7,stroke:#16a34a,color:#14532d
    style X fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
```

### What the user should see

| Situation | Core response |
|---|---|
| First installation | Show the source, version, dependencies and any expected interruption before proceeding. |
| Returning after a trial | Offer to restore retained settings and validate them against the current version. |
| Download, installation or registration fails | Explain what failed, preserve the previous working version and offer a retry. Other modules continue operating. |
| Setup interrupted | Show **Setup required** and a **Resume setup** button. Avoid a second download. |
| Setup complete | Open the module overview and show the active operating mode. Physical control requires a separate, verified handover. |

**Development checkpoint.** Prove the workflow with the simulator first. Record the chosen installation method, supported versions, restart behaviour and rollback results in the system matrix as each stage is tested.

## 5. Leaving a trial

When HEAT is unchecked, explain which rooms and devices are affected. Offer a backup and make temporary disablement the default.

| Choice | Software | Settings and schedules | Learning data |
|---|---|---|---|
| Disable temporarily | Keep | Keep | Keep |
| Uninstall and retain settings | Remove | Keep | Keep |
| Uninstall and erase module data | Remove | Delete | Delete |

Cancel pending actions, check dependencies and verify equipment handover before releasing ownership. If handover fails, explain the unresolved state and stop removal. Require separate confirmation for permanent deletion. Preserve shared holidays, tariffs, safety records and other modules. Home Assistant Recorder has its own retention policy.

**Migration warning.** Legacy HEAT and Core both use the Home Assistant domain `zeal`. Detect the existing installation before writing files. Back up and preview mappings, migrate to distinct module identities, then verify rollback and single ownership before enabling control.

## Founding principles

Owner direction: design for later expansion into hotels, offices and other building types without developing commercial functionality today.

| ID | Principle |
|---|---|
| DP-001 | Building agnostic: no mandatory floors, room types or fixed building layouts. |
| DP-002 | Modular: add editions and services without redesigning core. |
| DP-003 | Scalable: avoid arbitrary hard-coded limits; validated resource limits remain necessary. |
| DP-004 | Equipment agnostic: use capability-based adapters for different technologies and manufacturers. |
| DP-005 | Flexible relationships: separate physical spaces, control zones and energy sources. |
| DP-006 | Extensible occupancy: permit later booking and commercial occupancy adapters. |
| DP-007 | Extensible security: permit future scoped roles and permissions; enforce current authorization server-side. |
| DP-008 | Independent safety: protection independent of building type, UI and licensing. |
| DP-009 | Backward compatibility: versioned configuration and documented migrations. |
| DP-010 | Progressive complexity: keep simple installations simple. |
| DP-011 | Defined interfaces: documented, versioned module contracts. |
| DP-012 | No speculative development: implement only current approved scope; preserve reasonable extension points. |

## Scope boundary
ZEAL 2.0 retains the existing domestic development roadmap and DHW-first validation. Commercial booking integrations, guest access, multi-building management, commercial capacity certification and specialist building controls are deferred. The candidate BLD requirements in BUILDING_VARIANT_REVIEW.md are future considerations, not current release acceptance requirements. No commercial compatibility claim.

## Design review gate
For each architecture decision, assess whether it unnecessarily prevents future building types, equipment, occupancy models or scale. Prefer simple extensible data models and interfaces over unused frameworks. Record material tradeoffs in design decisions. Safety and current acceptance requirements take precedence. Numerical capacity targets remain unapproved.

## DP-013 — Accessible essential service override
Provide a simple manual heating and hot water control path independent of normal scheduling and optimisation logic, retaining safety and manufacturer limits. Document dependence on HA and equipment communication and existing local fallback. Additional physical fallback hardware is not mandated in current scope.
