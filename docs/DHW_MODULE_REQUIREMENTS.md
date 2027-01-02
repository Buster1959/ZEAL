# ZEAL-019 — DHW Module Requirements
Version 0.1 | 2026-11-30 | Owner approved 2026-11-30 (requirements and design direction; no implementation or physical control authorized)
Module: `zeal_dhw` (ADR-001). Basis: DHW-001–015, ZEAL-005, ZEAL-007 SCHD-009, ZEAL-016, ZEAL-017 ADHW, ZEAL-018. First plug-in module. No implementation or physical control authorized.

## 1. Objectives
1. Use the cheapest energy that meets demand: heat stored water mainly in off-peak periods (owner point a).
2. Bath-ready: water at the configured delivered temperature and volume for the evening bath, nominally 16:00–19:00 (owner point b).
3. Daytime usability: always hot enough for a shower or washing up (owner point c).
4. Do not compete with space heating at times rooms need to change temperature (owner direction 2026-11-30).
5. Safety and hygiene independent of optimisation (SFT-013/014, ADHW-007).

## 2. Reference installation evidence (owner's system, 27–30 Nov 2026, read-only)
Evidence for design only; not universal values.
- Heat source: Vaillant aroTHERM plus via HA integration; DHW and space heating share the heat pump. Cylinder Vaillant VIH RW GB 250 BES: actual 236.3 L, EN 12897 usable 211 L, standing loss 1.41 kWh/24 h (rated), ≈0.27 kWh per °C whole cylinder. Coil reheat figures (40.7 kW) are boiler-rated and not applicable; observed heat-pump charge ≈6 kW (34→43 °C in 25 min).
- Installer design specification (owner, 2026-11-30): capacity 250 L, 1 refill per day, hot water temperature 52 °C, reheat time 48 min, maximum recovery time 90 min, DHW bivalence point −20 °C.
- No thermostatic mixing valve (TMV) fitted (owner, 2026-11-30).
- Water heater: `water_heater.domestic_hot_water_0`, modes Manual / Time Controlled / Off / Cylinder Boost, 35–70 °C, currently Manual; legionella "temperature reached" reported unknown.
- Existing automation: 00:01 48 °C, 06:01 standard, 16:01 evening, 19:01 standard; season from `sensor.season`.
- Findings:
  - F1 No DHW charge occurred overnight on any of three nights; all charges were daytime (Sat 19:28, Sun 17:04 and 18:12, Mon 16:02). Raising the setpoint did not start a charge; the controller reheat hysteresis appears ≥6 K.
  - F2 Setpoint 40 °C allowed the cylinder to fall to ≈34 °C before reheat (Mon ≈12:00–16:00).
  - F3 `sensor.season` reported autumn on 30 Nov (astronomical season), selecting summer/autumn targets in late November.
  - F4 Evening draws reduced the cylinder sensor to 31–33 °C, followed by peak-time reheats.
  - F5 Overnight loss ≈0.1 °C/h (consistent with rated standing loss); daytime decline ≈1 °C/h attributed to use. No secondary circulation pump is installed although the controller exposes a circulation time programme (owner confirmed).
  - F6 Integration unavailable briefly twice; fixed-time automation does not recover a missed transition.
  - F7 DHW energy and efficiency sensors unavailable; DHW cost cannot currently be measured.
  - F8 DHW charges at 17:04 and 18:12 coincided with the evening space-heating period.
- Tariff — working estimate (owner decision 2026-11-30; final tariff unresolved and not to block design): E.ON Next Drive Smart as published 28 Oct 2026, off-peak 00:00–06:00 6.5p/kWh, day 34.322p/kWh; no separate peak band, but 16:00–19:00 is treated as a protected period because of bath demand and space heating. Tariff is configuration, not code; replace when confirmed.

## 3. Requirements
| ID | Requirement |
|---|---|
| DHWM-001 | Tariff-aware charging: plan charges by estimated cost per kWh of stored heat (unit price ÷ estimated heat-pump efficiency at the forecast outdoor temperature and target), preferring configured off-peak windows and avoiding configured peak windows. Missing tariff or efficiency data falls back to configured fixed windows. |
| DHWM-002 | Charge mechanism: a setpoint change alone is not assumed to start a charge. Use a capability-verified mechanism (e.g. Cylinder Boost mode or boost switch) through the Core gateway, confirm the charge started and finished, and record the outcome. Mechanism and its side effects must be evidenced per equipment model (ZEAL-014) before active use. |
| DHWM-003 | Daytime comfort floor: configurable minimum usable stored temperature (proposed default 42 °C for review). Effective standing setpoint = floor + controller reheat hysteresis (declared at setup, then observed). The UI shows the floor, not the raw setpoint. |
| DHWM-004 | Bath / event readiness: user sets one or more daily events (time, delivered temperature, volume; default bath 16:00–19:00 window, 40 °C at tap, 120 L — assumed, owner to confirm). Compute required stored temperature from cylinder volume, estimated mains inlet temperature (seasonal table or outdoor proxy, labelled estimate), configurable pipe-loss allowance and expected other use. Plan the charge so the target is met at event start; report "ready / at risk / not ready" with reasons. |
| DHWM-005 | Space-heating coordination: where DHW and space heating share a heat source, a DHW charge interrupts space heating. DHW plans charges outside Heat-declared warm-up and comfort-change windows (via proposed MC-012), and outside configured protected periods when no Heat module is installed. Exceptions: stored temperature below the safety/comfort floor, or hygiene cycle due, which take priority after a configurable maximum deferral. Default priority order: safety and hygiene > DHW floor > space-heating comfort change > DHW optimisation. Arbitration is performed by Core (SYS-004, ARC-05). |
| DHWM-006 | Secondary circulation: setup asks whether a secondary hot-water circulation (return) loop with pump exists. A controller-exposed circulation programme is not evidence a pump is fitted. If absent, ignore circulation programmes. If present, offer usage-aligned circulation schedules and include loop loss in planning. Show the guidance text in §4. |
| DHWM-007 | Seasons: seasonal targets use configurable meteorological seasons or outdoor-temperature bands; never rely solely on astronomical seasons. Weather compensation per ADHW-003 optional. |
| DHWM-008 | Hygiene cycle: configurable periodic high-temperature cycle, scheduled in off-peak by default, with status, last completion and overdue alert; catch-up after holiday (HOL-003/010). Respect and observe the manufacturer function; do not duplicate or disable it without evidence (SFT-013). Storage above a configurable scald threshold requires recorded confirmation of a thermostatic mixing valve on relevant outlets. Reference installation: no TMV, so routine planned storage is capped at the installer design temperature (52 °C); any higher hygiene cycle requires separate owner approval of scald controls. |
| DHWM-009 | Away / holiday: optional link to Core holiday and occupancy (presence, alarm state); reduced target while away within hygiene constraints; plan [holiday recovery](#holiday-recovery) by the return time and account for the first subsequent event. |
| DHWM-010 | Reconciliation: recompute desired state on startup, integration recovery, tariff/schedule edits and missed transitions; never replay stale commands (SCH-008, SCHD-007). |
| DHWM-011 | Measurement: report DHW energy, cost and efficiency from equipment sensors where available; otherwise estimate heat from temperature rise × cylinder capacity and label as estimate. Unavailable sensors are reported, not treated as zero. |
| DHWM-012 | Comfort feedback: optional "too cold / just right / too hot" after an event; bounded adjustment proposals for user approval (ADHW-006). |
| DHWM-013 | Monitor and shadow first: compare planned charges with actual behaviour of the existing automation before any active trial (DHW-012, SAFE-001). |

## 4. Setup questions (installer flow)
Cylinder model or volume and standing loss; heat source and whether it also provides space heating; controller reheat hysteresis (or "unknown — observe"); manufacturer hygiene/legionella function setting; thermostatic mixing valve fitted (yes/no/unknown); typical bath volume and preferred time; tariff windows and rates; **secondary circulation loop**.

Guidance text for secondary circulation (user-facing):
> Some homes have a small pump that keeps hot water moving in a loop between the cylinder and the taps, so hot water arrives instantly. It uses energy all the time it runs. Your controller may show a "circulation" timer even if no pump is fitted.
> To check: (1) at the cylinder, look for a small pump (often Grundfos or Wilo) on a pipe that returns into the cylinder, usually lower down; (2) after a few hours without hot water use, open the hot tap furthest from the cylinder — if it runs hot within a few seconds, you probably have a loop. If unsure, choose "Not sure" and ZEAL will treat it as not fitted and not control any circulation timer.

## 5. Interface
Everyday: readiness card ("Bath ready at 17:30 ✓" / at-risk reason), stored and estimated delivered temperature, estimated usable volume, next charge and reason, today's DHW cost (measured or estimated), active boosts/holiday. Quick actions: Boost now, Extra bath tonight, bath time for today, Away until. Feedback after events. Alerts: not ready by event, hygiene overdue, equipment unavailable, forced daytime/peak charge. Installer: floor, hysteresis, maximum temperature, tariff windows, protected periods, circulation, hygiene, scald confirmation. Contextual Diagnose on readiness and charge decisions (ZEAL-015).

## 6. Proposed contract change
Space-heating coordination requires modules to publish forward demand plans, not only current intents. Proposed MC-012 added to ZEAL-018 as draft pending approval.

## 7. Open questions
Controller hysteresis value (unknown — observe read-only; evidence ≥6 K); whether manufacturer legionella protection is deliberately disabled (unknown — assume unknown, observe read-only, do not change); typical bath volume (assumed 120 L); Cylinder Boost behaviour and side effects (observe read-only first); mains inlet temperature source; default floor and scald thresholds.

## Revision history
0.1 Initial draft from owner review of existing automation and three days of read-only evidence.
0.1c Owner approved 2026-11-30.
0.1b Tariff fixed as working estimate (E.ON Next Drive Smart, 6.5p 00:00–06:00 / 34.322p day); removed from open questions.
0.1a Added installer design specification and owner answers: no TMV (52 °C routine cap), hysteresis unknown, legionella and bath volume assumptions.

## Owner automation baseline · 22 December 2026

[ASHP Hot Water Temperature](ASHP_HOT_WATER_BASELINE.yaml) is the supplied reference for migration and regression tests. Keep it outside the Home Assistant automation loader. Do not enable a second writer. The simulator compares the reference target using a simulated seven-day mean. It does not operate the plant, deliver notifications or confirm disinfection.

Preserve the fallback to the ASHP outdoor sensor then 10 °C, daily transitions, recovery triggers, mode checks, boost and notification behaviour when evaluating changes. First Sunday means calendar days 1–7, never a fixed four-week interval. On that morning the 04:00 boost trigger still fires with the hygiene target. The 06:01 change can interrupt elevated storage. A three-hour timeout produces an alert, not an automatic retry. The one-hour follow-up is a spot reading with a 2 °C tolerance, not evidence of a continuous hold. Restart reapplication does not resume an interrupted wait. Resolve these limitations and DHWM-008 safeguards before considering live control.

## Simulator 0.1.4 — scheduled Legionella exception

This supersedes the preview-only behaviour for the virtual cylinder. The checkbox defaults to off. With it enabled the selected 60–65 °C target applies from 00:30 inclusive to 06:01 exclusive in local time on the first Sunday, or every N calendar days from a selected date. The virtual equipment ceiling is 65 °C. The controller separately limits ordinary requests to 52 °C or a lower equipment limit. On expiry or opt-out the next evaluation stops or reduces any continuing charge. Stored water may remain hot. Keep the scalding warning visible.

Active describes a simulated time window, without certifying temperature exposure or cycle completion. Production, the independent shadow reference and manufacturer protections are unchanged. Do not use the simulation ceiling for physical equipment.

## Holiday recovery

HOL-004 / DHWM-009 · Design agreed 22 December 2026. Implementation pending.

Core owns one local return time. DHW aims to have water ready by that time, even when no bath is booked. Space heating plans independently. Only planned recovery may resume early within the holiday setback. Independent hygiene and safety controls retain priority.

Enable preheating, off-peak preference, recovery-rate learning and necessary peak top-ups by default. Use the normal seasonal boost target within routine limits. Never use the hygiene exception for return heating.

1. Estimate the time needed from cylinder readings and reliable recovery history. Reserve at least the configurable minimum lead time (default three hours). Allow longer for slow recovery. This is a planning allowance, not a minimum heater runtime.
2. For every return time, compare the last usable overnight off-peak window before arrival with later heating. Include standing losses and any expected top-up in the cost. If cheaper, schedule the charge as late as feasible in that window, finishing before arrival. For a return during the window, use only the portion before the deadline.
3. If there is no usable saving, tariff data is unavailable or the window has passed, plan backwards from arrival using the reserved lead time. If already late, reassess immediately. Skip heating when the forecast already meets the target.
4. Recheck the forecast after overnight heating and before the latest viable top-up. Request only the remaining shortfall if permitted. Plan around protected periods and shared plant constraints. If readiness is unlikely, show the reason and expected temperature beside the return time.
5. Recalculate after restarts, tariff changes and holiday edits. Invalidate obsolete requests on cancellation or early return. If Vaillant Away blocks charging, verify independent DHW release before relying on it. Preserve heating setback and flag unsupported combinations. Simulation and shadow modes must never operate the plant.

### TC-HOL-004 acceptance checks

- With a cheaper 00:00–06:00 window and a cold tank, consider overnight recovery for 07:00, 12:00, 16:00 and 22:00 returns. Verify no peak top-up when the forecast is sufficient.
- For 16:00 without savings, reserve from 13:00 with the default minimum, or 12:00 for a four-hour recovery. Complete before a 16:00 protected period.
- For 04:00, finish by 04:00 even if the tariff ends at 06:00. Test a short holiday, a clock change, stale readings, disabled top-ups, a blocked appliance and a revised return after restart.
