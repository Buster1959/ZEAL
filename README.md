# ZEAL

[![ZEAL Core and DHW architecture](docs/ZEAL_ARCHITECTURE.svg)](docs/SYSTEM_MATRIX.md)

**[Core and DHW system matrix](docs/SYSTEM_MATRIX.md)** · Architecture diagrams, component status and trial log. Update affected rows and diagrams with each interface or deployment change.

ZEAL is a modular, local Home Assistant system for heating, hot water and (later) cooling. **ZEAL Core** (this repository, integration domain `zeal`) provides the shared services; **modules** such as Hot Water and Heating are installed separately and plug into Core.

> **Development build — no physical control.** This version runs modules in *simulation*, *monitor* and *shadow* modes only. It cannot control real equipment: Core's command gateway refuses every request for non-virtual equipment, and *active* mode is not available. Install it on a **development** Home Assistant, not alongside ZEAL-Heat (both use the `zeal` domain until the planned Heat migration).

[Core 1.0 readiness, scheduler comparison and simulation guide](docs/CORE_V1_READINESS.md)

## What Core provides
- Module registry with versioned contract and compatibility checks ([ZEAL-018](docs/MODULE_CONTRACT.md), [ZEAL-020](docs/MODULE_INTERFACE.md))
- Evaluation loop: modules return *intents*, *demand plans* and *status*; they never call Home Assistant services
- Arbitration by priority, equipment ownership, central gateway and Core-enforced safety rules (e.g. maximum stored hot-water temperature)
- Namespaced, versioned storage per module; bounded decision log
- One ZEAL panel: **Home · module** switcher, whole-home overview, per-module tabs, Setup (module modes, tariff, recent decisions)

## Development install
1. Copy `custom_components/zeal` into your development HA `config/custom_components/`.
2. Optional reference module: copy `dev/custom_components/zeal_sim` the same way.
3. Restart HA, then **Settings → Devices & services → Add integration → ZEAL**, then add **ZEAL Simulation**.
4. Open **ZEAL** in the sidebar.

The simulation module models a 236 L cylinder (≈6 kW charge, standing loss from the BES 250 data), heats in the off-peak window, tops up before the evening bath when needed and stays out of the protected 16:00–19:00 period. Use *DHW → Overview → Boost now* to run a one-off simulated bath boost. The card shows an estimated ready time and stops the virtual charge at the configured bath target. Use **Cancel boost** to end it early. **Guest boost** remains separate in *DHW → Overrides*. The live tank and Vaillant boost state are read-only observations.

## Writing a module
See [ZEAL-020](docs/MODULE_INTERFACE.md) and `dev/custom_components/zeal_sim` as the reference:
- `manifest.json`: `"dependencies": ["zeal"]`
- Register from `async_setup_entry` with `custom_components.zeal.contract.async_register_module`
- Controller: pure `evaluate(snapshot) -> ControllerResult`, no Home Assistant imports
- Views: Web Components served from your module, using `/zeal_static/core/components.js`
- CI: run the contract test kit and `scripts/check_module_purity.py`

## Tests
```
pip install -r requirements_test.txt
pytest
```

## Licence
[PolyForm Noncommercial 1.0.0](LICENSE). Commercial use, for example in a hotel, holiday let or other business, needs a separate licence from the author.
