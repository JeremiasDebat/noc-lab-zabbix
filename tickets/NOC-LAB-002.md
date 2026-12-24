# NOC-LAB-002 · Branch Office Network Outage

**Simulated incident** · BRANCH-01 · High (branch), Average (local interface) · Connectivity restored

## Impact

Disabling `veth-noc` interrupted ICMP and HTTP traffic from the monitoring server to `10.77.20.2`. The web service remained available inside the branch. No real customers were affected.

## Checks

- After a VM reboot, the transient namespace, `veth` pair and HTTP service were recreated. Zabbix showed ICMP availability 1, 0% loss, failed step 0 and HTTP 200.
- With the link down, the monitoring server received 0 of 4 ICMP replies. `curl` timed out after 5006 ms with exit code 28.
- The `sede-http` unit was still active. From inside the `sede` namespace, `curl` returned HTTP 200 and the expected content. This isolated the failure to the link.

## Intervention

I brought `veth-noc` back up after approximately 3 min 39–40 s. The HTTP service stayed active throughout the test.

## Result

Ping returned 4/4 replies with 0% loss and a mean RTT of 0.079 ms. The web check returned HTTP 200 and the expected content. Both network problem events resolved.

| Problem event | Duration | Estimated detection delay |
|---|---:|---:|
| Link down | 4 min 01 s | 18 s |
| Network Down | 3 min 01 s | 66 s |

The delay estimates assume the clocks were aligned. Event durations differ from the time the link was disabled.

A **Web Service Down** problem event began at the **Network Down** recovery and lasted 30 s. A manual HTTP check had already succeeded. Paired histories suggested stale HTTP samples during ICMP recovery. The exact cause remained unconfirmed.

## Retest after tuning

The HTTP rule was changed to require two consecutive successful ICMP checks and two consecutive failed web checks. During a second link outage, **Network Down** lasted 1 min 30 s and **Link down** lasted 3 min. Both resolved. The manual check returned HTTP 200. No new HTTP problem event appeared in the captured list.

The operator confirmed a clean status afterward without an additional screenshot. External notification delivery was not verified. The [next test](NOC-LAB-003.md) isolated the HTTP service.
