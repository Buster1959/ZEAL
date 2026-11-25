# Conditional Scheduling — ZEAL-007 extension
Version 0.1 | Draft for owner review
CS-001 Basic time/mode/target scheduling remains default; optional advanced conditions generated from configured capability registry.
CS-002 Typed conditions for temperature, humidity, occupancy, calendar, tariff, solar surplus, battery state, window state and source availability where supported. Validate units, measurement roles and freshness.
CS-003 Explicit AND/OR groups; future nested groups supported by versioned expression model. No arbitrary executable user code.
CS-004 Evaluate within active schedule window on relevant state changes and reconciliation; configurable hysteresis and sustained condition duration; equipment minimum run/off constraints remain authoritative.
CS-005 Three-valued evaluation true/false/unknown; unknown does not silently become false or true. Default for optional conditional task is no new conditional demand and recompute configured baseline, subject to safety; alternative validated fallback explicitly configured. Never substitute missing safety evidence.
CS-006 Define end action and false-condition action explicitly: resume baseline or remove task demand; retain independent protection and other valid demands. No direct equipment switching.
CS-007 Show condition values, freshness, evaluation and reason codes through Diagnose; report all known blockers and unknowns.
CS-008 Validate conflicts, source/controller/sensor compatibility, permissions and safety at save and runtime. Preserve invalidated tasks and flag them.
CS-009 Tariff/solar optimisation only within user-authorized comfort bounds; source fallback only through validated arbitration. No safety or master override bypass.
CS-010 Test AND/OR/unknown, threshold hysteresis, sustained duration, stale data, restart, midnight, overlapping tasks, fallback, and zero physical writes in read-only modes.
Open: exact expression schema, threshold defaults, fallback policy, UI layout, RTM integration and implementation. No live control authorized.
