# ZEAL Core 0.1.1 review findings

This development build controls virtual equipment only. Contract 1.0 is unchanged.

| Finding | Behaviour covered by tests/test_core.py |
| --- | --- |
| CR-01 | Reject higher-priority requests from other modules before ranking eligible commands. |
| CR-02 | Remove expired commands before arbitration. |
| CR-03 | Prevent overlapping controller calls after timeout. Discard late results and retry after the worker exits. A permanently blocked worker requires intervention. |
| CR-04 | Isolate malformed expiry data so healthy modules still run. |
| CR-05 | Resolve the implicit charge target from reported state and cap it at the configured maximum. |
| CR-06 | Release a running virtual charge when entering Monitor or Shadow. |

Run python -m pytest tests/ -q in the Home Assistant test environment.
