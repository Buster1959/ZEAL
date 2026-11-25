# ZEAL-006 — Hazard Register
Version 0.1 | 2026-11-25 | Draft
Basis: ZEAL-005 SFT-001–031 and ZEAL-002 architecture; master manual override approved in principle. Domestic scope; no commercial claims.

## Risk method
Proposed severity 1 negligible, 2 minor, 3 moderate injury/property damage, 4 serious injury/major damage, 5 fatal/life-threatening. Likelihood 1 rare, 2 unlikely, 3 possible, 4 likely, 5 almost certain. Score S×L; 1–4 low, 5–9 medium, 10–19 high, 20–25 critical. Likelihood definitions need exposure/time basis before quantitative use. Severity values below are provisional credible worst-case screening, not validated risk ratings. All likelihood, initial score, residual severity/likelihood/score, acceptance and evidence remain TBD. All hazards OPEN; severity 5 requires explicit review regardless of score. No high/critical residual risk accepted for active commissioning; lower scores do not alone establish acceptability. Verify independent protections and reduce risk as far as reasonably practicable; unresolved safety-critical prerequisites block affected control.

## Register
| ID | Hazard | Initiating cause | Consequence | Provisional S | Proposed mitigation (not verified) | SFT trace | Proposed verification |
|---|---|---|---|---|---|---|---|
| HAZ-001 | Loss of space heating | Scheduler crash, holiday or tariff error | Cold exposure, especially vulnerable occupants; frozen pipes | 5 | Master override independent of scheduler; local fallback documented | 026–031,018 | Inject scheduler failure; verify complete heat delivery |
| HAZ-002 | Loss of hot water | Incorrect schedule, stuck override, DHW command failure | Loss of hygiene and essential service | 3 | Master DHW override; confirmation and fallback instructions | 008,026–031 | Inject scheduler and command failures; verify supported boost |
| HAZ-003 | Excess room temperature | Stuck demand, wrong target or sensor | Heat exposure, property damage | 5 | Validated limits, local thermostat protection, bounded commands | 001–008,017 | Inject stuck demand and invalid targets |
| HAZ-004 | DHW hygiene failure | ZEAL interrupts disinfection or prolonged low target | Microbial growth and serious illness | 5 | Preserve manufacturer programme; observe real cycle; inhibit uncertain writes | 013–014,018 | Observe cycle and simulate overlap/restart |
| HAZ-005 | Scalding | Excess cylinder/outlet temperature or boost | Severe burns | 5 | Manufacturer limits and installation-specific outlet protection; no arbitrary target | 001,004,013,020 | Verify limits and independent protection documentation |
| HAZ-006 | Condensation during cooling | Dewpoint margin lost or stale sensor | Water damage, mould, electrical hazard | 5 | Validated sensing, inhibit cooling and safe plant transition | 006,015–016,022 | Inject humidity/temperature faults and verify transition |
| HAZ-007 | Unprotected emitter cooled | TRV stuck open or isolation failure | Condensation and property damage | 4 | Verify isolation; inhibit/shutdown cooling | 015–016 | Inject stuck valve and failed isolation |
| HAZ-008 | Cooling shutdown fails | Lost communications or failed plant command | Continued condensation risk | 5 | Independent protection and validated shutdown; no activation without evidence | 008,010,015–016 | Simulate lost shutdown and verify independent response |
| HAZ-009 | Insufficient plant flow | Closed valves while pump/plant running | Equipment damage or unsafe operation | 4 | Validate flow paths and manufacturer interlocks | 004–005,017,027 | Simulate all valves closed and delayed valve response |
| HAZ-010 | Conflicting plant modes | Heating/cooling/DHW competing intents | Loss of service or equipment damage | 4 | Shared plant arbitration and final gateway checks | 002,007,017 | Simultaneous demand tests |
| HAZ-011 | UFH overheating | Stuck relay or excessive target | Burns, floor damage, fire | 5 | Independent floor limits; approved control path | 004,010,017 | Verify local limiter and simulate stuck demand |
| HAZ-012 | Unexpected physical command | Simulation/shadow leak or queued command | Unintended equipment operation | 4 | Mode gate, revoke pending commands, virtual adapters | 002–003,011,023 | Assert zero physical writes across mode transitions |
| HAZ-013 | Stale or invalid sensor | Unavailable, wrong units or implausible value | Incorrect demand or missed hazard | 5 | Validate freshness, units and plausibility; hazard-specific fallback | 006,022 | Inject stale, unknown and malformed values |
| HAZ-014 | Restart unsafe state | Stale intent replay or lost lockout | Unsafe operation or interrupted hygiene | 5 | Persistent lockout, recompute, revalidate | 009,013,029 | Restart during lockout and manual override |
| HAZ-015 | External competing controller | HA automation or local device changes | Oscillation, lost demand or unsafe mode | 4 | Ownership checks and conflict warning; inhibit affected writes | 007,008 | Inject external changes |
| HAZ-016 | False success indication | Service accepted but equipment fails | Occupant believes heat/water restored | 4 | Separate requested, confirmed and unknown; alert failure | 008,024,028 | Reject/timeout commands and inspect UI |
| HAZ-017 | Manual override unavailable | Scheduler dependency or inaccessible UI | Prolonged cold exposure or loss of hot water | 5 | Separate manual path; accessible controls; document HA dependency | 026–031 | Crash scheduler and exercise manual control |
| HAZ-018 | Manual override defeats protection | Unsafe target or forced plant demand | Scald, overheating or equipment damage | 5 | All manual intents through gateway; safety precedence | 001–002,027–028 | Attempt unsafe manual targets and interlock bypass |
| HAZ-019 | Override persists unexpectedly | Expiry/restart fault or forgotten override | Overheating, loss of service, energy waste | 4 | Explicit duration/status/cancel; revalidate on restart | 029,009 | Test expiry, restart and return to auto |
| HAZ-020 | HA/network/power failure | Host crash or connectivity loss | Loss of essential service or unsafe retained state | 5 | Document local controls and independent protections; no software fallback guarantee | 010,031 | Verify equipment behaviour and local recovery |
| HAZ-021 | Diagnostics failure | Disk full, purge or logging exception | Missed warning or blocked protective action | 4 | Bound logs; separate active faults and safety state | 019,024 | Inject full disk and purge |
| HAZ-022 | Unsafe configuration | Wrong entity mapping or unauthorized change | Wrong equipment controlled | 5 | Validate topology, authorization and commissioning | 004,020 | Inject wrong mappings and unauthorized requests |
| HAZ-023 | Fault reset premature | Acknowledgement clears active hazard | Unsafe restart | 5 | Validate recovery; separate acknowledgement/reset | 021 | Attempt reset while fault persists |
| HAZ-024 | Licence or module failure | Protected FLOW disabled or exception | Unsafe retained cooling or unrelated service loss | 5 | Validated transition and fault isolation; safety independent of licence | 010–012,015 | Inject licence loss and module crash |
| HAZ-025 | Time/calendar error | DST, clock jump, overlapping events | Missed heat or hygiene schedule | 4 | Recompute current policy; protect hygiene; manual override | 009,013,018,026 | DST and clock jump tests |
| HAZ-026 | Unsafe migration/rollback | Competing controllers or incomplete handover | Loss of heat or unexpected demand | 4 | Revoke ownership and validate handover | 007,011,023 | Simulate rollback and competing controller |
| HAZ-027 | Excess cycling | Rapid demand changes or repeated retries | Plant wear, failure and loss of heat | 4 | Manufacturer anti-cycle limits and bounded retries | 008,017 | Inject noisy demand and rounding mismatch |
| HAZ-028 | Safety response delayed | Queue backlog or event loop stall | Hazard persists beyond tolerable duration | 5 | Hazard-specific deadlines and independent protection | 010,022 | Load/fault tests and deadline verification |

## Lifecycle and ownership
Proposed hazard owner: responsible edition/core engineering lead; named owner and acceptance authority TBD. Each hazard requires equipment-specific exposure, existing independent protections, safe state, response deadline, dependencies, initial/residual risk, test ID and evidence, owner and acceptance decision. Reopen after changes, incidents or new equipment. No physical testing of dangerous conditions without controlled procedure and approval. Virtual tests do not establish physical protection effectiveness.

## Gates
DHW: disinfection observability, manufacturer protection, scald limits, manual boost and restart evidence. Heat: complete delivery path, vulnerable occupant continuity, ownership, UFH protection. FLOW: dewpoint, isolation, shutdown and independent protection evidence. Core: zero writes in read-only modes, manual path independence from scheduler, restart and failure handling. Manual override cannot operate if HA/gateway/communications unavailable; physical fallback hardware not mandated by current scope, but independent protections remain required. Document existing local fallback and limitations. No active control authorization.

## Outstanding
Risk criteria approval, per-installation safe-state matrix, response deadlines, named owners, test IDs and RTM links, evidence and residual risk acceptance. 

## Water supply and pressure — additional open hazards
| ID | Hazard | Cause | Consequence | Provisional S | Proposed mitigation | SFT trace | Verification |
|---|---|---|---|---|---|---|---|
| HAZ-029 | Low/lost heating circuit pressure | Leak, failed expansion vessel, loss of fill | Loss of heating, pump/plant damage | 4 | Respect manufacturer pressure limits and lockouts; inhibit affected demand when verified unsafe; no automatic refill | 032–035 | Simulate low pressure, unavailable sensor and plant lockout |
| HAZ-030 | Domestic mains supply loss/low pressure | Utility outage, isolation or supply fault | Loss of usable DHW; equipment-specific risks | 4 | Separate supply from sealed heating; apply equipment-specific DHW policy; preserve unaffected heating | 032–035 | Simulate supply loss with healthy heating circuit |
| HAZ-031 | Insufficient cylinder water | Drain, leak or supply/configuration fault | Dry heating, overheating or equipment damage | 5 | Independent dry-fire/level protection where required; inhibit affected heating on verified unsafe condition; no inference from mains pressure alone | 032–035 | Virtual fault injection and independent protection evidence |
| HAZ-032 | Water leak or abnormal pressure | Pipe rupture, expansion/relief fault | Flooding, burns, property damage | 5 | Respect independent pressure/relief protection; supported isolation only if validated; alert occupant | 032–035 | Simulate leak and high-pressure alarms |
| HAZ-033 | Unsafe recovery after water fault | Supply restored but circuit empty, airlocked or fault persists | Equipment damage or recurrent hazard | 4 | Verify recovery prerequisites and manufacturer reset rules; no automatic refill or blind reset | 034–035 | Simulate supply restoration with persistent plant fault |
All five hazards OPEN; likelihood and residual risk TBD. Severity provisional. No physical fault induction authorized.
