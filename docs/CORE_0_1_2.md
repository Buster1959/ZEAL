# ZEAL Core 0.1.2 restart recovery

On registration Core loads module settings and runtime from Home Assistant storage. Successful configuration migrations are saved so later starts do not repeat them. A newer schema rejects registration to avoid downgrading data.

Missing stores use first-run defaults, including Simulation. A failed Core read or malformed tariff or modes container selects Monitor for this startup. An invalid individual mode, malformed module settings or failed module read selects Monitor for that module. Check the recovery_monitor audit entries and repair the saved data before restoring the intended mode. A storage provider returning None cannot be distinguished from first use.

## Timed overrides

Modules can include an overrides mapping in ControllerResult.runtime_update. Each target has an ISO 8601 valid_until with an explicit UTC offset, plus module-specific fields. Example runtime state follows.

    {"overrides": {"office": {"valid_until": "2027-01-04T17:00:00+00:00", "target": 20}}}

Core removes expired or malformed entries on registration and filters each snapshot. Other runtime fields remain module-owned. Modules validate their own payload and generate fresh intents for arbitration and safety checks. Core never replays gateway commands. This convention covers timed overrides only.

## Verification

Run python -m pytest tests/ -q in the Home Assistant test environment. Restart tests recreate Core against the same test storage. A full Home Assistant OS reboot remains a separate integration test.
