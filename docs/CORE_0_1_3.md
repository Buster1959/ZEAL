# ZEAL Core 0.1.3 diagnostics

Open ZEAL Setup as an administrator. Module health describes controller evaluations only. Pending means no result yet, healthy means the last evaluation succeeded, and fault means a timeout, exception or invalid output. Availability follows the same evaluation result. Check Last success for freshness. These indicators cannot confirm the condition of physical equipment.

Errors exclude timeouts. Both totals reset when the module registers again. Consecutive faults reset on success. A timed-out worker is counted once while further evaluations are suppressed until it returns. Home Assistant Repairs opens a controller issue on failure and clears it on success or removal.

Equipment lists virtual targets owned by each module. Recent decisions shows the latest 50 audit entries. Review the request, priority, simulation outcome and reason for any rejection or changed target. Monitor and Shadow show previews only. Repeated identical outcomes are suppressed. The bounded log is held in memory and resets on Core restart.
