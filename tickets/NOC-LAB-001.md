# NOC-LAB-001 · Branch Office HTTP Service Outage

**Simulated incident** · BRANCH-01 · Average · Service restored

## Impact

The web service at `10.77.20.2:8000` became unavailable while the branch remained reachable over ICMP. No real customers were affected.

## Checks

- Before the test, the transient `sede-http` unit was active. Ping returned 4/4 replies with 0% loss. `curl` returned HTTP 200 and the expected page.
- After the controlled stop of `sede-http`, the unit was inactive. Ping still returned 4/4 replies. `curl` returned error 7 when connecting to TCP port 8000.
- Zabbix raised **Web Service Down**. The rule at the time required two failed web checks and a successful latest ICMP check. No **Network Down** problem event appeared.

## Intervention

Starting `sede-http` failed because the transient unit no longer existed. I recreated it with `systemd-run` in the `sede` network namespace, binding the Python HTTP server to `10.77.20.2:8000`.

## Result

The unit became active. `curl` returned HTTP 200 and the expected content. ICMP availability remained at 1 throughout the hour shown in the graph. The web scenario returned to 0 failed steps.

Zabbix resolved two problem events lasting 9 min 30 s and 31 s. They overlapped by 1 s. Item history showed one sustained outage. The second event began at the time of an ICMP sample. The evidence did not establish the evaluation order or the cause of the duplicate.

The exact intervention times were unavailable, so detection and recovery latencies were not calculated. External notification delivery was not verified.
