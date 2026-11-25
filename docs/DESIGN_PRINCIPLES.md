# ZEAL — Core Design Principles
Version 0.1 | 2026-11-25
Owner direction: design for later expansion into hotels, offices and other building types without developing commercial functionality today.

| ID | Principle |
|---|---|
| DP-001 | Building agnostic: no mandatory floors, room types or fixed building layouts. |
| DP-002 | Modular: add editions and services without redesigning core. |
| DP-003 | Scalable: avoid arbitrary hard-coded limits; validated resource limits remain necessary. |
| DP-004 | Equipment agnostic: use capability-based adapters for different technologies and manufacturers. |
| DP-005 | Flexible relationships: separate physical spaces, control zones and energy sources. |
| DP-006 | Extensible occupancy: permit later booking and commercial occupancy adapters. |
| DP-007 | Extensible security: permit future scoped roles and permissions; enforce current authorization server-side. |
| DP-008 | Independent safety: protection independent of building type, UI and licensing. |
| DP-009 | Backward compatibility: versioned configuration and documented migrations. |
| DP-010 | Progressive complexity: keep simple installations simple. |
| DP-011 | Defined interfaces: documented, versioned module contracts. |
| DP-012 | No speculative development: implement only current approved scope; preserve reasonable extension points. |

## Scope boundary
ZEAL 2.0 retains the existing domestic development roadmap and DHW-first validation. Commercial booking integrations, guest access, multi-building management, commercial capacity certification and specialist building controls are deferred. The candidate BLD requirements in BUILDING_VARIANT_REVIEW.md are future considerations, not current release acceptance requirements. No commercial compatibility claim.

## Design review gate
For each architecture decision, assess whether it unnecessarily prevents future building types, equipment, occupancy models or scale. Prefer simple extensible data models and interfaces over unused frameworks. Record material tradeoffs in design decisions. Safety and current acceptance requirements take precedence. Numerical capacity targets remain unapproved.

## DP-013 — Accessible essential service override
Provide a simple manual heating and hot water control path independent of normal scheduling and optimisation logic, retaining safety and manufacturer limits. Document dependence on HA and equipment communication and existing local fallback. Additional physical fallback hardware is not mandated in current scope.
