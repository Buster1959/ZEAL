# DHW shadow trial

The production automation in dev/dhw_shadow_publish.yaml publishes six states and a UNIX timestamp every minute and on changes. Keep the existing heater automation in charge. The production broker forwards only zeal/shadow/dhw/v1 outbound at QoS 0, without retention or bridge notifications. Use a dedicated destination login. Never commit credentials. This LAN trial uses plain MQTT and trusts the local network and test broker.

On the test instance, configure MQTT against its own broker, install zeal_sim and zeal_shadow from dev/custom_components alongside ZEAL Core, and add zeal_shadow: to configuration.yaml. The receiver writes local diagnostics and notifications only. The simulator status page and Recorder show sensor.zeal_dhw_shadow and sensor.zeal_shadow_{reference,setpoint,tank,delta}.

Difference = reported setpoint minus the reference recalculated at the snapshot time in Europe/London. Weather may have changed since the production automation last ran. A match does not prove a heating action occurred. The heartbeat checks transport freshness, not Vaillant measurement freshness. Samples older than 150 seconds are rejected. The receiver checks expiry every 15 seconds. Missing seven-day means use the outdoor fallback. Missing both marks the comparison incomplete.

To retire, disable ZEAL DHW shadow telemetry, restore the prior broker customization setting during a maintenance window, restart that broker, then remove the dedicated destination login and test receiver. Do not disable the existing ASHP automation.

## Thermal learning trial (zeal_shadow 0.2.0)

On the Mac, verify Buster1959/ZEAL and fast-forward clean feat/core-skeleton checkouts on the Mac and 203. Run python3 tests/test_shadow_thermal.py and the full development tests on 203. On success back up the test component, deploy only dev/custom_components/zeal_shadow to VM 105 under config/custom_components, validate configuration and restart test HA. Leave 101 and the outbound bridge unchanged. Verify the comparison sensors still update and sensor.zeal_dhw_learning leaves Stale within two heartbeats. Roll back the test component on regression. Stop 203 after testing. Keep 105 available for the agreed shadow trial.

The learner reads the existing snapshots. Optional ambient is a numeric string in °C from the cylinder area, omitted when missing or stale. The current production publisher omits it. Profiles separate room-assisted and tank-only measurements and use 5 °C outdoor bands (lower edge, or unknown). Store persists up to 60 rate/duration pairs per profile, direction and starting tank band. Windows restart after gaps over 150 seconds, a restart or profile changes.

Inspect status and attributes over several days. A drop of 0.5 °C within five minutes suggests a draw and triggers a 30-minute exclusion. These provisional thresholds need validation against actual sensor resolution. Heating samples cover rises of at least 1 °C over 5–60 minutes. Quiet two-hour windows estimate apparent loss, normalised by tank-to-room difference when available. Check against known draws, sensor lag and overnight periods. Flat readings, mixed use and sparse weather coverage can limit results. A heartbeat alone cannot prove sensor freshness.

After three samples per required band, warming_minutes estimates active warming to the reported setpoint, excluding startup delay. loss_c_per_hour estimates current apparent cooling. Samples may come from the same cycle. Neither figure establishes confidence, consumption volume or equipment operation. No control or scheduling decisions use them.

## Outdoor temperature warning (zeal_shadow 0.2.1)

The test instance posts one local Home Assistant notification when the seven-day
mean is unavailable. It updates that notification if the source changes between
the current outdoor sensor and the fixed 10 °C default. The shadow sensor's
`outdoor_warning` attribute drives amber banners on the ZEAL overview and DHW
status page even if the notification is dismissed. Stale data retains the last
warning until a fresh numeric mean returns. Check `sensor.outdoor_temp_7d_mean`
and `sensor.ashp_outdoor_temperature` on the source instance. No plant commands
or production notifications are sent.
