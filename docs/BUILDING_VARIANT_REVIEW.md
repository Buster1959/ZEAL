# ZEAL — Building variant design review
Version 0.1 | Draft for owner review
This is a proposed requirements extension, not approved scope or verified compatibility.

## Building scenarios
Bungalow/house: optional floors, multiple sources. Flat: communal plant, limited authority, local emitter control. Hotel: room turnover, guest/staff permissions, shared plant, public areas and DHW. Church/hall: large spaces, intermittent events, long warm-up, frost and fabric protection. Office/retail: opening hours, meeting bookings, exceptions. Holiday rental: booking-driven occupancy, guest override expiry. Warehouse: large zones, stratification, frost protection. Care/healthcare: specialist safety, hygiene, continuity and regulatory needs; excluded from initial supported scope pending independent validation. Mixed use: independent policies and shared dependencies.

## Proposed requirements (candidate IDs, not baselined)
BLD-001 Flexible optional hierarchy of site/building/floor/area/space; allow flat topology, stable IDs and user-defined labels.
BLD-002 Separate physical spaces, logical control groups, hydraulic/electrical zones and energy sources; many-to-many relationships with validated ownership.
BLD-003 Support open spaces, multiple sensors per space, multiple emitters and shared or externally controlled plant; no assumed authority.
BLD-004 Support continuous, scheduled, calendar/event, manual, booking-driven and sensor-assisted occupancy; unknown occupancy explicit; sensor absence alone cannot prove vacancy.
BLD-005 Support configurable preconditioning, event end, cancellations, overlapping events, seasonal exceptions and occupancy-specific overrides.
BLD-006 Scope holiday, override and occupancy policies by space/group/building; distinguish property closure from guest vacancy.
BLD-007 Role/scoped access for administrators, operators, staff and guests; enforce server-side; if HA authorization cannot enforce isolation, do not expose guest access. No guest personal data required for basic scheduling.
BLD-008 Support equipment with read-only, local setpoint, demand-request or full authorized control; shared external plant remains outside ZEAL ownership.
BLD-009 Support independent energy systems, shared meters, optional energy allocation and distinguish estimates; no billing-grade claims.
BLD-010 Define building-specific safety constraints, including fabric/frost/condensation, floor limits, hygiene and ventilation dependencies; no replacement of statutory or manufacturer safety controls.
BLD-011 Scale and fault isolation tested using representative small and large building profiles; quantitative limits TBD.
BLD-012 Optional features and simple setup for small properties; advanced configuration progressively disclosed.
BLD-013 Multi-building/multi-tenant administration is a separate scope decision; initial single HA installation boundary retained.
BLD-014 Configurable event-driven preheat and recovery; no guaranteed comfort by event start without validated thermal model.

## Architecture implications
Topology graph rather than mandatory property-floor-room tree. Occupancy policies attach to spaces and groups independently of equipment. Equipment authority is explicit per resource. Resolve overlapping policies deterministically; avoid duplicate control and unsafe group overrides. Keep local safety and manufacturer controls independent. Role enforcement, calendar privacy, commercial scale and shared plant constraints require detailed design and tests.

## Validation profiles
Single-room flat with communal plant; bungalow without floors; multi-floor house with ASHP and electric UFH; church with event calendar and multiple sensors; hotel with independent room controls, public areas and shared plant; office/hall with overlapping events; mixed-use building with independent schedules. Include unavailable sensors, restart, conflicting overrides, denied access, external plant unavailable, event cancellation and shared plant faults.

## Scope and approval
Design for extensibility, not universal compatibility. Initial release remains domestic/small-building development and DHW validation unless owner changes scope. Commercial hotel/church deployment requires separate commissioning, capacity, safety and regulatory review. No healthcare or life-critical use claim. Candidate requirements need FR/NFR classification, owner approval, RTM entries and architecture revision before implementation.
