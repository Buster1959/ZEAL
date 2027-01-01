# ZEAL module tracker

**1 January 2027 · v1.0 in development**

| Module | Next milestone |
| --- | --- |
| [Core](#core) | Clean install and module lifecycle acceptance |
| [DHW](#dhw) | Bath readiness windows and forecast evidence |
| [Heat](#heat) | Plan migration from standalone Heat |

**Release scope** — Core must work independently. DHW is the first optional module. Heat follows once the shared scheduler is stable.

**Next development milestone** — Implement bath readiness windows in DHW and record a timestamped pre-window forecast alongside the first fresh measured cylinder temperature at the window boundary. Keep the current production automation in control during the shadow trial.

| Profile | Initial bath readiness window |
| --- | --- |
| Working from home | 18:00–19:30 |
| Weekend at home | 16:00–19:00 |
| London day | Skip by default. Opt in for 19:00–21:00. |
| Away abroad | Suspend bath-related charging during the holiday. Apply the relevant profile on return. |
| Spontaneous bath | Show readiness and the estimated recovery time on request. |

Keep the fixed 17:30 simulation available as a regression case. Package Core and DHW independently for a shadow-capable release candidate. Active DHW requires separate evidence from a supervised Vaillant handover and rollback trial.

## Core

**Core 0.1.6 on Test HA VM 105**

- [x] Shared weekly scheduler with five-minute intervals, Home Day, holidays and overrides.
- [x] Enable and disable registered modules while retaining settings.
- [x] Separate Home from module views and show a 24-hour schedule.
- [ ] Verify only enabled modules appear. Check that each period explains its target and failed saves show the reason beside Save.
- [ ] Test a clean Core-only installation, restart, storage failure and rollback.
- [ ] Verify module compatibility, download, setup and removal with explicit choices for retaining or deleting data.
- [ ] Test automatic public holidays and recurring work-from-home days.

[Core readiness](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/CORE_V1_READINESS.md) · [Design principles](https://github.com/Buster1959/ZEAL/wiki/Design-Principles)

## DHW

**Simulator 0.1.7 and shadow receiver 0.2.2 on Test HA VM 105**

- [x] Compare simulated decisions with observed hot-water data without issuing commands.
- [x] Preserve learning history through the last verified update.
- [x] Review several days of setpoint comparisons. The three-day review had 4,805 matches in 4,852 valid records. Large differences cleared at the schedule boundary.
- [ ] Verify a persistent warning when the seven-day outdoor mean falls back to another source.
- [ ] Implement readiness windows, day overrides and paired forecast and measured outcome records. Validate across the supported profiles.
- [ ] Separate water draws from gradual cooling. Collect at least three usable heating samples per relevant outdoor temperature band and check predictions against independent cycles.
- [ ] Test holiday return preheating using the last cheaper window or minimum lead time. Check manual boost and override priority.
- [ ] Simulate Legionella scheduling, temperature limit restoration, scald warnings and interrupted cycles.
- [ ] Package DHW separately. Demonstrate safe handover and rollback before considering live control.

[Shadow trial](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/DHW_SHADOW_TRIAL.md) · [DHW requirements](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/DHW_MODULE_REQUIREMENTS.md)

## Heat

**Standalone 0.16.6 · Guest calendar controls verified on Production HA · Core module pending**

- [x] Standalone Heat supports room schedules, copying, quick changes, occupancy and guest setbacks.
- [ ] Map rooms, zones and radiator valves to the shared scheduler.
- [ ] Test guest stays, vacancy setbacks and manual changes across schedule boundaries.
- [ ] Rehearse migration and rollback with a single controller writing each setpoint.

**Migration warning** — Standalone Heat and Core both use the Home Assistant domain `zeal`. Do not install them together on one instance.

[Standalone Heat](https://github.com/Buster1959/ZEAL-Heat) · [System matrix](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/SYSTEM_MATRIX.md)

## Verification log

| Date | Evidence |
| --- | --- |
| 1 Jan 2027 | [e9c09ed](https://github.com/Buster1959/ZEAL/commit/e9c09ede32009a6e745d207657046a083fe92c88) · Core 0.1.6 and simulator 0.1.7 loaded on Test HA. Verified reset, Protected Period help, weekly schedule and fresh shadow match. [Receiver 0.2.2](https://github.com/Buster1959/ZEAL/commit/ddbc39f650631264cfde83644b3432957dbc9932) retained 36 stored warming samples. Replay found 48 candidate cooling samples. New live cooling samples remain to be verified. |
| 26 Dec 2026 | [b4e745d](https://github.com/Buster1959/ZEAL/commit/b4e745d3db7dd413958679a62b34c2ae529db007) · 109 Python tests passed. UI checks covered navigation, module scope, validation, saving, empty days and overnight periods. HA deployment pending. |
| 24 Dec 2026 | [1b4ed29](https://github.com/Buster1959/ZEAL/commit/1b4ed29aba5edfdfdebf92023ada164ab4bcbae8) · Test HA reported **Match** and learner **Observing**. This was a point-in-time check. |

At each milestone, record the date, commit, test result and verified installed version. Keep deployment pending until confirmed in Home Assistant.
