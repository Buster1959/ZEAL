# ZEAL Core and domestic hot water

**System matrix · 24 December 2026** · [Core 0.1.4 and shadow 0.2.0 source](https://github.com/Buster1959/ZEAL/tree/4b2302d6d7bdb756c339b5c262e3cf07ece0f41e) · [Trial procedure](DHW_SHADOW_TRIAL.md)

**Who controls the cylinder?** The existing Home Assistant automation on VM 101 issues the real commands. VM 105 has two separate jobs. It compares real readings with a reference schedule and runs a virtual cylinder. The learner reads the telemetry. Its estimates do not feed the controller.

[![ZEAL architecture showing the one-way connection between the real cylinder and the test environment, with a separate simulation](ZEAL_ARCHITECTURE.svg)](ZEAL_ARCHITECTURE.svg)

[View full size](ZEAL_ARCHITECTURE.svg) · [Editable diagrams.net drawing](ZEAL_ARCHITECTURE.drawio)

For architecture changes, download the drawing and open it in diagrams.net. Edit the shapes and connectors, save the source and export an SVG with the same base name. Review both files alongside the matrix in the same change.

## 1. Production and observation

Arrows show the intended data direction. The diagram describes the deployment design. Check the trial log for evidence of what is running.

```mermaid
flowchart TB
  subgraph prod["VM 101 · Production Home Assistant"]
    A["Existing ASHP automation"] -->|mode, target, boost| V["Vaillant and real cylinder"]
    V -->|tank, setpoint, mode, boost| P["Snapshot publisher"]
    O["Outdoor sensor and seven-day mean"] --> P
    P --> B["Production Mosquitto"]
  end
  B -->|one-way DHW topic| T
  subgraph test["VM 105 · Read-only observation"]
    T["Test Mosquitto"] --> R["zeal_shadow · validate timestamps"]
    R --> C["Compare reported and reference setpoints"]
    R --> L["Thermal learner"]
    C --> S["Shadow sensors and Recorder"]
    L --> H["Local rate history"]
    L --> D["Learning status and estimates"]
  end
  classDef live fill:#fce8d8,stroke:#a34513,color:#542307
  classDef read fill:#dcf5ee,stroke:#12705b,color:#123a32
  class A,V live
  class R,C,L,D,H,S read
```

**Transport.** The [publisher](../dev/dhw_shadow_publish.yaml) sends a snapshot every minute and on changes. Only `zeal/shadow/dhw/v1` crosses the outbound bridge. There is no return command path. A recent snapshot confirms transport freshness only. An unchanged upstream reading may still be stale.

## 2. Inside the simulator on VM 105

```mermaid
flowchart TB
  UI["ZEAL panel · Setup, Schedule, Status"] -->|WebSocket| Core["Core runtime and module registry"]
  Plan["Holiday periods and guest boost"] --> Snap["Evaluation snapshot"]
  Tariff["Tariff and local time"] --> Snap
  Core --> Snap
  Snap --> DHW["zeal_sim · DHW controller"]
  DHW -->|requested action and reasons| Check["Core validation and safety rules"]
  Check --> Gate["Command gateway"]
  Gate -->|simulation only| Tank["Virtual cylinder"]
  Tank -->|next evaluation| Snap
  Gate -->|physical target| Stop["Refused"]
  DHW -->|readiness and explanation| View["Status and diagnostics"]
  Check -->|decision history| View
  View --> UI
  classDef sim fill:#e3edff,stroke:#345ab0,color:#152e62
  classDef blocked fill:#ffe8ea,stroke:#be3448,color:#741426
  class Snap,DHW,Tank sim
  class Stop blocked
```

Core passes schedule and tariff context to a registered controller. The controller proposes actions. Core checks them before the gateway can change virtual equipment. Monitor and shadow modes do not actuate equipment. The two diagrams meet at the user reviewing the results, with no automatic handoff from learning to control.

## Development changes awaiting trial

[Core 0.1.6 readiness and scheduler comparison](CORE_V1_READINESS.md) describes the local simulation milestone. The VM 105 diagram above continues to describe the deployed trial.

```mermaid
flowchart TD
  Weekly["Weekly targets"] --> Resolve["Core schedule selection"]
  Home["Home Day and WFH"] --> Resolve
  Manual["Manual expiry"] --> Resolve
  Resolve --> Context["Module snapshot"]
  Energy["Fixed tariff"] --> Context
  Registry["Enabled modules"] --> Context
  Context --> Sim["DHW simulator"]
  Sim --> Checks["Existing safety gateway"]
  Checks --> Virtual["Virtual cylinder"]
```

## 3. System matrix

**Existing** identifies the production baseline. **Implemented** describes repository code. **Virtual** means simulation only. **Trial active** means telemetry is arriving and model validation remains open. **Design** has no operating path yet.

| ID | Owner and function | Inputs → result | Status | Verification or next step |
|---|---|---|---|---|
| P1 | VM 101 · [ASHP baseline](ASHP_HOT_WATER_BASELINE.yaml) | Outdoor mean and clock → real target, boost and alerts | Existing | Keep the existing automation as sole ZEAL trial baseline. The YAML is a reference copy. |
| P2 | VM 101 → 105 · [MQTT bridge](DHW_SHADOW_TRIAL.md) | Six states and timestamp → test broker | Trial active | Fresh snapshots confirmed. Routing unchanged. |
| O1 | VM 105 · [receiver](../dev/custom_components/zeal_shadow/__init__.py) | Snapshot → reference, setpoint, tank and delta | Implemented | Verify stale detection and comparison after restart. A match cannot prove heating occurred. |
| L1 | VM 105 · [thermal learner](../dev/custom_components/zeal_shadow/thermal.py) | Tank trend and outdoor band → warming minutes to reported setpoint | Trial active | Compare with measured rises. Startup delay is excluded. |
| L2 | VM 105 · same learner | Quiet windows and possible draws → apparent loss in °C/h | Trial active | Compare overnight cooling with known draws. Suspected draws are excluded, never converted into litres. |
| L3 | Cylinder area · optional ambient input | Room reading → loss adjusted by tank-to-room difference | Receiver ready | Fit sensor and map a fresh ambient reading into the publisher. Existing publisher omits it. |
| C1 | [Core runtime](../custom_components/zeal/runtime.py) | Registration, tariff, time and equipment → controller snapshot | Implemented | Test registration, recovery, timeouts and invalid controller output. |
| C2 | [Shared schedule](../custom_components/zeal/schedule.py) | Five-minute slots, holiday and boost → shared state | Implemented | Check overlaps, clock changes and boost lockout during holiday. |
| D1 | [DHW simulator](../dev/custom_components/zeal_sim/controller.py) | Virtual tank and comfort settings → charge request or idle reason | Virtual | Test off-peak heating, bath shortfall, protected periods and comfort floor separately. |
| D2 | DHW simulator · overrides | Holiday, guest boost and hygiene window → virtual priority decision | Virtual | Check hygiene window expiry, routine limit restoration and scald warning. Simulation cannot certify disinfection. |
| C3 | [Gateway](../custom_components/zeal/gateway.py) | Checked request → virtual change or refusal | Implemented | Confirm physical targets and active mode remain refused. |
| C4 | [ZEAL panel](../custom_components/zeal/frontend/zeal-panel.js) | Configuration and status → operator views | Implemented | Review save feedback and distinguish virtual state from observed values. |
| C5 | [Weekly profiles](../custom_components/zeal/weekly.py) | Declared targets, temporary selections and local time → requested values | Virtual | Exercise Home Day, WFH, clock changes and cancellation. |
| C6 | Installed module management | Enabled flag → controller participation | Virtual | Restart, preserve settings and reject disabled commands. Download and removal remain open. |
| C7 | Electricity rates | Local off-peak windows → shared price | Virtual | Test overlapping windows, midnight, flat rates and revision conflicts. |
| C8 | Module navigation | Enabled modules and permissions → scoped tabs, timeline and source table | Virtual | Confirm Home and DHW remain separate with one installed module. Check inactive and empty weeks. |
| F1 | [Return recovery](DHW_MODULE_REQUIREMENTS.md#holiday-recovery) | Shared deadline and costs → overnight preheat or minimum lead time | Design | Test a 16:00 return with and without tariff savings. |
| F2 | [Adaptive scheduling](ADAPTIVE_DHW.md) | Validated learning → recovery allowance and cooling forecast | Design | Validate predictions on independent cycles before connecting to scheduling. |
| F3 | Vaillant and heating coordination | Shared holiday → physical Away, independent recovery and manual boost | Design | Verify device capabilities and ownership before enabling any writes. |

## 4. Development and deployment

```mermaid
flowchart LR
  M["Mac · coordinate work"] -->|sync| G["GitHub · feat/core-skeleton"]
  G -->|clean fast-forward| Dev["203 · development tests"]
  Dev -->|tested build| VM["105 · test HA"]
  VM -->|trial evidence| Log["Review and update matrix"]
  Log --> G
```

No deployment to production is implied. Record the actual revision on each guest separately from GitHub. Stop 203 at session close. Keep 105 running only for an agreed trial.

### Trial log

| Date | Revision | Evidence | Outstanding |
|---|---|---|---|
| 22 Dec 2026 | [4b2302d](https://github.com/Buster1959/ZEAL/commit/4b2302d6d7bdb756c339b5c262e3cf07ece0f41e) | Seven [standalone tests](../tests/test_shadow_thermal.py) passed using synthetic data | Full suite on 203, deploy shadow 0.2.0 to 105, verify sensor freshness and persisted history. |
| 23 Dec 2026 | [4b2302d](https://github.com/Buster1959/ZEAL/commit/4b2302d6d7bdb756c339b5c262e3cf07ece0f41e) | 203 passed 7 standalone tests and 82 total suite tests at 16ef599 with identical code. Backed up 0.1.0 and verified checksums on 105. HA check and restart passed. Learner observing and comparison refreshed twice. 203 stopped. | Seven-day mean absent. Outdoor fallback in use. Investigate reference difference and verify learning history after sufficient samples. |

For the first trial, inspect `sensor.zeal_dhw_shadow` and `sensor.zeal_dhw_learning`. Record observed heating time, predicted warming time, quiet cooling rate, suspected draws and missing estimates. Three samples per required band can unlock an estimate even within one cycle. That is insufficient evidence of reliable performance across seasons.

### Keep this page current

For each change to a component, interface or deployment, update its row and affected arrows in the same pull request. Keep row IDs stable. Add a dated trial entry with revision, target, tests, outcome and unresolved issues. Promote a trial only after verification on the named guest. Link to the supporting evidence without publishing private telemetry or credentials.
