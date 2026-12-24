# NOC-LAB-003 · HTTP Outage Retest

**Simulated incident** · BRANCH-01 · Average · Service restored, duplicate reproduced

## Impact

Stopping `sede-http` interrupted web access to `10.77.20.2:8000` while the network stayed reachable. No real customers were affected.

## Checks

- The unit was inactive. Ping returned 4/4 replies with 0% loss and a mean RTT of 0.054 ms. `curl` returned error 7 when connecting to TCP port 8000.
- The rule then required two failed web checks and two successful ICMP checks. Zabbix raised **Web Service Down** approximately 46 s after the stop, assuming aligned clocks. No new **Network Down** problem event appeared.

## Intervention

I recreated the transient `sede-http` unit with `systemd-run`. The unit reported active, but the immediate `curl` check still returned error 7. On a later check, `ss` inside `sede` showed the listener on `10.77.20.2:8000`. The page returned HTTP 200 with the expected content. No further restart was observed. The delay until readiness was not measured precisely.

## Result

The first capture showed recovery times with blank status cells. A later history check confirmed that the same trigger resolved both problem events.

| Problem event | Duration |
|---|---:|
| Primary | 1 min 29 s |
| Secondary | 31 s |

The events overlapped by 2 s. All ten ICMP samples succeeded. The HTTP scenario recorded four consecutive failures followed by five successful checks. The second problem event began at the time of an ICMP sample. The samples showed no second HTTP outage and did not establish the internal evaluation order.

The dashboard and latest data later agreed on failed step 0, HTTP 200 and 10.12 ms. The alert adjustment from the [network test](NOC-LAB-002.md) still allowed a duplicate during HTTP recovery. Its cause remained open at the end of this test. External notification delivery was not verified.
