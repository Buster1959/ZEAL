# ZEAL module tracker

**2 January 2027 · v1.0 in development**

| Module | Next milestone |
| --- | --- |
| [Core](#core) | Clean install and module lifecycle acceptance |
| [DHW](#dhw) | Bath readiness estimate and forecast evidence |
| [Heat](#heat) | Plan migration from standalone Heat |

**Release scope** — Core must work independently. DHW is the first optional module. Heat follows once the shared scheduler is stable.

**Next DHW milestone** — Validate an estimated bath-ready time using live cylinder readings. Keep the everyday interaction simple: show Ready now or an estimated wait, with a one-off Boost now action. A weekend preference is optional. Use the shared Holiday setting to pause bath-specific heating. Automatic work-location profiles remain deferred.

Test HA supports a simulated bath boost that ends when the virtual cylinder reaches the configured bath target. Guest boost in Overrides is independent. The Vaillant boost switch is monitored read-only. Package Core and DHW independently for a shadow-capable release candidate. Live DHW control requires a supervised handover and rollback trial.

## Core

**Core 0.1.8 on Test HA VM 105**

- [x] Shared weekly scheduler with five-minute intervals, Home Day, holidays and overrides.
- [x] Enable and disable registered modules while retaining settings.
- [x] Separate Home from module views and show a 24-hour schedule.
- [ ] Verify only enabled modules appear. Check that each period explains its target and failed saves show the reason beside Save.
- [ ] Test a clean Core-only installation, restart, storage failure and rollback.
- [ ] Verify module compatibility, download, setup and removal with explicit choices for retaining or deleting data.
- [ ] Test automatic public holidays and recurring work-from-home days.

[Core readiness](https://github.com/Buster1959/ZEAL/blob/feat/core-skeleton/docs/CORE_V1_READINESS.md) · [Design principles](https://github.com/Buster1959/ZEAL/wiki/Design-Principles)

## DHW

**Simulator 0.1.9 and shadow receiver 0.2.2 on Test HA VM 105**

- [x] Compare simulated decisions with observed hot-water data without issuing commands.
- [x] Preserve learning history through the last verified update.
- [x] Review several days of setpoint comparisons. The three-day review had 4,805 matches in 4,852 valid records. Large differences cleared at the schedule boundary.
- [ ] Verify a persistent warning when the seven-day outdoor mean falls back to another source.
- [x] Show measured tank and Vaillant boost status alongside the simulated bath estimate. End a one-off simulated boost at the bath target and leave guest boost independent.
- [ ] Record pre-boost readiness estimates and compare them with independently observed Vaillant recovery cycles.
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
| 2 Jan 2027 | [914a7bc](https://github.com/Buster1959/ZEAL/commit/914a7bc734250800f03e04f270d7944d41f799a4) · Core 0.1.8 and simulator 0.1.9 loaded on Test HA. GitHub Python, HACS and Hassfest checks passed. Tests cover automatic cutoff, no rearming after completion and independent guest boost. |
| 1 Jan 2027 | [e9c09ed](https://github.com/Buster1959/ZEAL/commit/e9c09ede32009a6e745d207657046a083fe92c88) · Core 0.1.6 and simulator 0.1.7 loaded on Test HA. Verified reset, Protected Period help, weekly schedule and fresh shadow match. [Receiver 0.2.2](https://github.com/Buster1959/ZEAL/commit/ddbc39f650631264cfde83644b3432957dbc9932) retained 36 stored warming samples. Replay found 48 candidate cooling samples. New live cooling samples remain to be verified. |
| 26 Dec 2026 | [b4e745d](https://github.com/Buster1959/ZEAL/commit/b4e745d3db7dd413958679a62b34c2ae529db007) · 109 Python tests passed. UI checks covered navigation, module scope, validation, saving, empty days and overnight periods. HA deployment pending. |
| 24 Dec 2026 | [1b4ed29](https://github.com/Buster1959/ZEAL/commit/1b4ed29aba5edfdfdebf92023ada164ab4bcbae8) · Test HA reported **Match** and learner **Observing**. This was a point-in-time check. |

At each milestone, record the date, commit, test result and verified installed version. Keep deployment pending until confirmed in Home Assistant.
