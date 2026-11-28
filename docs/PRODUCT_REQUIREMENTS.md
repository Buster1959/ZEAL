# ZEAL-001 — Product Requirements and Scope
Version 0.3 | Draft for owner approval

## 1. Vision
Unified modular local Home Assistant energy and climate management: comfort, energy cost reduction, equipment/property protection and accessible household operation. Renewable energy optimisation is a future capability, not a Phase 1 dependency.

## 2. Product structure
ZEAL is the product. ZEAL Core (domain `zeal`, this repository) contains shared scheduling including standalone climate scheduling, tariffs, equipment, safety, diagnostics, configuration and the unified UI. Editions are separately installable modules that depend on Core: DHW, Heat, FLOW (protected, private); Dry is a future extension. See [ADR-001](adr/ADR-001-core-and-installable-modules.md) and [ZEAL-018 Module Contract](MODULE_CONTRACT.md).


## Requirements specifications
- [ZEAL-001-FR Functional requirements](FUNCTIONAL_REQUIREMENTS.md)
- [ZEAL-001-NFR Non-functional requirements](NON_FUNCTIONAL_REQUIREMENTS.md)

Existing requirement IDs retained. The two specifications supersede the combined v0.2 requirements, which remain in Git history. Mixed requirements cross-reference the companion document.

## Delivery and scope

1. Interface and modular foundation, simulated only.
2. Common scheduler and visual editor.
3. DHW development and virtual/monitor/live testing with approval.
4. Complete setup and standalone Schedule integration.
5. Heat integration and live winter testing after shadow comparison.
6. FLOW protected activation and safety validation.
7. Migration and HACS release. Dry later, timing to agree.
Each phase requires approved requirements/design, hazard review, test criteria and owner approval before progression. Initial release is development-only, no physical outputs. Existing repositories remain untouched.

## 11. Open decisions
Heat migration tooling, supported HA versions, module distribution UX, tariff provider interfaces, precise schedule limits, device ownership contracts, DHW disinfection evidence and safeguards, FLOW licensing, Dry timing. Advanced access enforcement and external automation detection require design review. All requirements are draft until owner approval.



## Revision history
0.1 Initial draft.
0.2 Holiday, overrides, multiple energy systems and bounded diagnostic retention.
0.3 Split functional and non-functional requirements; no functional implementation. Quality targets remain subject to approval.
