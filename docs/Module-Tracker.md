# ZEAL module tracker

**26 December 2026 · v1.0 in development**

| Module | Next milestone |
| --- | --- |
| [Core](#core) | Verify 0.1.6 in test Home Assistant |
| [DHW](#dhw) | Validate predictions in shadow mode |
| [Heat](#heat) | Plan migration from standalone Heat |

**Release scope** — Core must work independently. DHW is the first optional module. Heat follows once the shared scheduler is stable.

**Next test** — Back up test Home Assistant, deploy Core and simulator 0.1.6, then verify the schedule on phone and desktop. Confirm fresh comparisons and preserved learning history. Keep the existing automation in sole control.

## Core

**GitHub 0.1.6 · Last verified test deployment 0.1.5**

- [x] Shared weekly scheduler with five-minute intervals, Home Day, holidays and overrides.
- [x] Enable and disable registered modules while retaining settings.
- [x] Separate Home from module views and show a 24-hour schedule.
- [ ] Verify only enabled modules appear. Check that each period explains its target and failed saves show the reason beside Save.
- [ ] Test a clean Core-only installation, restart, storage failure and rollback.
- [ ] Verify module compatibility, download, setup and removal with explicit choices for retaining or deleting data.
- [ ] Test automatic public holidays and recurring work-from-home days.

[Core readiness](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/CORE_V1_READINESS.md) · [Design principles](https://github.com/Buster1959/ZEAL/wiki/Design-Principles)

## DHW

**Simulator 0.1.6 · Last tested on HA 0.1.5 · Shadow receiver 0.2.1**

- [x] Compare simulated decisions with observed hot-water data without issuing commands.
- [x] Preserve learning history through the last verified update.
- [ ] Review several days of comparisons and explain discrepancies. Verify a persistent warning when the seven-day outdoor mean falls back to another source.
- [ ] Separate water draws from gradual cooling. Collect at least three usable heating samples per relevant outdoor temperature band and check predictions against independent cycles.
- [ ] Test holiday return preheating using the last cheaper window or minimum lead time. Check manual boost and override priority.
- [ ] Simulate Legionella scheduling, temperature limit restoration, scald warnings and interrupted cycles.
- [ ] Package DHW separately. Demonstrate safe handover and rollback before considering live control.

[Shadow trial](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/DHW_SHADOW_TRIAL.md) · [DHW requirements](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/DHW_MODULE_REQUIREMENTS.md)

## Heat

**Standalone 0.16.5 · Installed version unverified · Core module pending**

- [x] Standalone Heat supports room schedules, copying, quick changes, occupancy and guest setbacks.
- [ ] Map rooms, zones and radiator valves to the shared scheduler.
- [ ] Test guest stays, vacancy setbacks and manual changes across schedule boundaries.
- [ ] Rehearse migration and rollback with a single controller writing each setpoint.

**Migration warning** — Standalone Heat and Core both use the Home Assistant domain `zeal`. Do not install them together on one instance.

[Standalone Heat](https://github.com/Buster1959/ZEAL-Heat) · [System matrix](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/SYSTEM_MATRIX.md)

## Verification log

| Date | Evidence |
| --- | --- |
| 26 Dec 2026 | [b4e745d](https://github.com/Buster1959/ZEAL/commit/b4e745d3db7dd413958679a62b34c2ae529db007) · 109 Python tests passed. UI checks covered navigation, module scope, validation, saving, empty days and overnight periods. HA deployment pending. |
| 24 Dec 2026 | [1b4ed29](https://github.com/Buster1959/ZEAL/commit/1b4ed29aba5edfdfdebf92023ada164ab4bcbae8) · Test HA reported **Match** and learner **Observing**. This was a point-in-time check. |

At each milestone, record the date, commit, test result and verified installed version. Keep deployment pending until confirmed in Home Assistant.
