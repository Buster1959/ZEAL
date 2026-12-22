# DHW shadow trial

The production automation in dev/dhw_shadow_publish.yaml publishes six states and a UNIX timestamp every minute and on changes. Keep the existing heater automation in charge. The production broker forwards only zeal/shadow/dhw/v1 outbound at QoS 0, without retention or bridge notifications. Use a dedicated destination login. Never commit credentials. This LAN trial uses plain MQTT and trusts the local network and test broker.

On the test instance, configure MQTT against its own broker, install zeal_sim and zeal_shadow from dev/custom_components alongside ZEAL Core, and add zeal_shadow: to configuration.yaml. The receiver writes only local comparison sensors. The simulator status page and Recorder show sensor.zeal_dhw_shadow and sensor.zeal_shadow_{reference,setpoint,tank,delta}.

Difference = reported setpoint minus the reference recalculated at the snapshot time in Europe/London. Weather may have changed since the production automation last ran. A match does not prove a heating action occurred. The heartbeat checks transport freshness, not Vaillant measurement freshness. Samples older than 150 seconds are rejected. The receiver checks expiry every 15 seconds. Missing seven-day means use the outdoor fallback. Missing both marks the comparison incomplete.

To retire, disable ZEAL DHW shadow telemetry, restore the prior broker customization setting during a maintenance window, restart that broker, then remove the dedicated destination login and test receiver. Do not disable the existing ASHP automation.
