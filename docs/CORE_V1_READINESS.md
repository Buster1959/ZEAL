# ZEAL Core 1.0 readiness

24 December 2026 · Development only

Core 0.1.6 is a simulation milestone. The module contract has its own version number. Contract 1.0 does not mean the product has passed acceptance.

## Scheduler comparison

| Behaviour | Visual Climate Scheduler · b4953d0 | ZEAL-Heat · c758dcc | Core development build |
|---|---|---|---|
| Weekly schedules | Per-room periods, active and next transition | Independent room timelines | Modules declare temperature targets. Seven editable days per target. Empty days carry forward, including the same weekday last week. |
| Reuse | Day copying | Schedule copying | Copy a day independently or reference a live weekend timetable for a temporary period. |
| Quick changes | Temporary overrides | Per-room or group changes | One target at a time. Choose 1, 2 or 4 hours or the next weekly change. |
| Occupancy | Outside the basic weekly engine | Guest stays and room preferences | Manual Home Day and working from home. Automatic holidays, recurring WFH, guest vacancy and group assignments remain open. |
| Control | Climate entities | Room and plant coordination | Virtual equipment only. Real requests remain blocked. |

Sources reviewed include the [visual engine](https://github.com/Buster1959/HA-Visual-Climate-Scheduler/blob/b4953d0/custom_components/visual_climate_scheduler/engine.py), [Heat occupancy model](https://github.com/Buster1959/ZEAL-Heat/blob/c758dcc/custom_components/zeal/scheduler/occupancy.py) and [Home Day policy](https://github.com/Buster1959/ZEAL/blob/856889b/docs/HOME_DAY.md).

## Try the simulation

1. Open **DHW → Schedule** as an administrator. Select the simulated water heater. Add a time and temperature, copy the day if useful, enable the profile and save the week. Changes use five-minute slots in the Home Assistant time zone.
2. Under **DHW → Overrides**, use **Home Day** for today or tomorrow. Sunday is the default. A live reference follows later edits. A copied day keeps its own values.
3. Apply **Working from home** to the same target. It takes priority until its selected local end time, initially 18:00. A manual target takes priority over both. Applying the same kind again replaces its existing period on that target. Next-change duration uses the next weekly transition at activation.
4. Cancel a period and check the recalculated schedule. The saved profile preview is a requested temperature. The simulated cylinder can constrain it to its comfort floor and storage ceiling. Hygiene, Away and guest boost are evaluated separately. The simulator checks schedules on evaluation, normally within one minute.
5. Under **Home → Setup**, adjust the fixed electricity tariff in p/kWh. Cheaper periods may cross midnight. No windows means a flat rate. Saving replaces the estimate for this installation.
6. Untick an installed module to stop its virtual work and keep settings, weekly schedules and history. Temporary target selections end when the module or weekly profile is disabled. Re-enable it to open setup. The independent shadow receiver continues observing. No module files are removed.

## Release gates

| Area | Evidence in development | Remaining before product sign-off |
|---|---|---|
| Scheduler | Civil time, clock changes, weekly editor, temporary priority, persisted calendar and revision checks | Automatic holiday input with diagnostics, recurrence, group editing, custom intervals, live preview refresh, target-specific capability types and transition timers |
| Modules | Installed module checkbox, persistence, virtual release, command rejection when disabled | Publish approved packages and compatibility metadata, verify integrity, test install and rollback, selective removal and recovery. Resolve the existing Heat integration domain collision before migration. |
| Energy | Editable daily GBP tariff and overlapping-window validation | Verify other tariff sources, stale inputs, holiday return recovery and competing plant requests |
| DHW | Reference simulator and separate observational learner | Independent forecast validation, separate DHW module, documented handover and failure tests |
| Diagnostics | Local audit, health, user-facing save feedback and shadow fallback warning | Test all views on desktop and mobile, accessibility, restart and storage failures on a separate test instance |
| Deployment | Local automated tests | Rehearse backup, upgrade and rollback without disturbing the ongoing shadow observation. Verify a clean Core-only installation and one with a module. |

Keep HEAT, FLOW and DRY as optional consumers. Each needs its own acceptance evidence. Do not use a version bump to enable physical control.
