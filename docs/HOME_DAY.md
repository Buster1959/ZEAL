# Home Day and Working from Home

Agreed design · 21 December 2026 · Planned, no runtime change

Core owns schedule selection under [ZEAL-018](MODULE_CONTRACT.md) and [ZEAL-020](MODULE_INTERFACE.md). [Heat room behaviour](https://github.com/Buster1959/ZEAL-Heat/blob/main/docs/HOME_DAY.md) applies this policy. This document is authoritative for shared behaviour. A public holiday at home is distinct from an Away period.

## Selection per target

Keep the seven weekly schedules intact. Resolve a temporary profile for each target in Home Assistant local time, including when calculating future transitions.

| Profile | Default source | Scope |
| --- | --- | --- |
| Home Day | Live Sunday reference | All occupied rooms by default, configurable |
| Working from Home (WFH) | Actual weekday schedule | Selected rooms only |

Each room can use its normal day, Saturday, Sunday, a custom profile or a fixed temperature for the interval. References follow edits immediately. Offer an explicit copy into an independent custom profile through the visual editor. DHW may opt into its own alternate time programme independently. Preserve hygiene and equipment limits.

Apply safety and frost protection first, then vulnerable-person safeguards, explicit manual override or boost, Away, WFH, Home Day and normal scheduling. Existing safety constraints always apply. Preserve guest vacancy restrictions unless explicitly overridden. Resolve overlaps per target so a WFH office can coexist with Sunday heating elsewhere. For the same profile prefer explicit requests over automatic events.

## Controls and lifecycle

Offer Home today (until local midnight), WFH today (suggest 18:00 with editable end), Home tomorrow (next local day), custom start/end, target selection and Cancel and resume. Require end after start. Show reason, affected rooms, source, expiry and next effective change. Cancellation of an automatic occurrence suppresses that occurrence only.

Persist intervals and cancellations across restarts. Use inclusive start and exclusive end. At expiry, cancellation, restart, source edit or higher priority change, recompute current policy including remaining events. Never restore a saved temperature. Use local calendar boundaries across clock changes. Provide resolved state and next transition through the Core policy snapshot. Modules submit intents through the existing gateway.

## Delivery and acceptance

1. Manual profiles, inheritance, custom copies, fixed targets, quick actions and expiry. Verify a Sunday edit follows through to Home Day while an independent copy stays unchanged. Restart during and after an interval and verify no stale override.
2. Opt-in regional public holidays via Home Assistant Workday and recurring WFH weekdays. Distinguish weekends from holidays using a holiday-specific configuration. Test a bank holiday Monday, a normal Saturday, overlapping WFH and an unavailable holiday sensor. On unknown input avoid starting a new automatic event and show a diagnostic.
3. Optional calendar events and predictive preheating. Test moved and cancelled events, midnight and both clock changes. Preheating must respect higher priorities.

Run shared cases in simulation before enabling equipment control. Existing installations retain weekly behaviour until configured.
