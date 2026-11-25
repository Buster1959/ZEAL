# ZEAL-016 — DHW-focused reuse and gap analysis
Version 0.1 | 2026-11-25 | Preliminary source review, proposed decisions
Scope: first DHW delivery; no production changes. Sources inspected on main: ZEAL-Heat tree 72fe55b699aeac4c530180467c5aded087bfcb13; HA-Visual-Climate-Scheduler tree b4953d006f78a9072a13742be52189726c77d230. Selected files inspected; frontend/editor/storage method inventory only. No tests executed or licence compatibility confirmed.
| Source | Finding | Decision |
|---|---|---|
| VCS engine.py (68c0670), Heat scheduler/engine.py (1b95af2) | Pure weekly active/next period, midnight carryover; local datetime construction without explicit DST resolution | Refactor one common engine; extend seasonal profiles, typed intents, DST and week-boundary tests |
| VCS models.py (d713808) | Schema 3, finite temperature and time validation, duplicate rejection, no fixed four-period limit; climate-only entity mapping | Extend generic service targets and capability-specific validation |
| VCS frontend panel (7ddc419), editor.py (0f2b40b) | Timeline drag, period rendering, copy/day grouping and save methods present | Candidate reuse after detailed UI review |
| VCS storage.py (41949ee) | ScheduleStorage load/save interface | Candidate refactor; separate config/runtime/safety state |
| Heat scheduler/away.py (9d2a23a) | Calendar/date range, timezone-aware validation, active/next boundary; room-temperature limits and boolean calendar input | Refactor holiday activation; DHW-specific policy and unknown state |
| Heat scheduler/occupancy.py (be32fff) | Persistent room stay state, manual override, comfort offset | Reuse pattern, defer guest room functionality; not DHW hygiene logic |
| Heat scheduler/overrides.py (3645cfc) | Pure 2h/4h/next-change calculation, room limits | Extend typed DHW boost, custom expiry, persistence and independent master override |
| VCS runtime.py (28c8f5b) | Startup reconciliation, event listeners, pending confirmation, catches service exceptions; direct climate.set_temperature and strict 0.01 comparison | Do not copy write path; adapt patterns to gateway, capability-aware confirmation and bounded retries; current inspected code still strict |
| VCS audit.py (8262ff6) | Persistent count-bounded audit, cause/outcome, export | Extend reason codes, age/byte retention, redaction, nonblocking safety |
## New or unverified for DHW
Equipment discovery and registry, water_heater adapter, central gateway and ownership, simulation/monitor/shadow modes, persistent disinfection inhibition and independent hygiene evidence, water fault handling, manual master path, conditional three-valued logic, contextual diagnostics, safe handover. No claim these are absent from all repositories; not established by inspected sources.
## Proposed delivery order
1. Confirm licence and review selected UI/storage/tests; specify module contracts and update RTM.
2. Build read-only discovery tool and collect Vaillant profile; observe manufacturer disinfection and protection behavior.
3. Build common typed schedule evaluator, seasonal profiles, UI shell/editor, reason codes, persistence and virtual adapter.
4. Build DHW adapter and gateway with no physical outputs; test reference schedule, override, unavailable data, restart, lockouts and ownership.
5. Monitor/shadow comparison with existing automation; approve safety evidence, handover and rollback before active trial.
6. Owner acceptance; only then expand Heat. Existing production repositories and automation unchanged.
Open: external service failure review, exact Vaillant capability evidence, hygiene policy and deadlines, UI/API, test IDs, licence and source revision verification. No code copied or tests run. No active control authorized.
