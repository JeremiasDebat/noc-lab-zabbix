# NOC Lab with Zabbix

[Español](README.md) · [Branch configuration](config/) · [Practice tickets](tickets/) · [Zabbix screenshots](docs/capturas/)

A monitoring environment for a simulated branch office on Linux. The project covers platform installation, metric collection, incident handling and service recovery.

**[Technical report · 16 pages](docs/informe.pdf)** · [Architecture](docs/arquitectura.md) · [Alert rules](docs/alertas.md#expresiones-de-zabbix-70) · [Results and data](evidencias/README.md)

The report, architecture notes, alert rules and data notes are in Spanish. The configuration notes and the tickets are in English.

![Windows manages a VM running Ubuntu Server, Zabbix and PostgreSQL. A virtual link connects the monitoring server to the simulated branch.](docs/topologia.png)

## Architecture

- **Platform.** Ubuntu Server 24.04 LTS on VirtualBox. The VM is managed from Windows using PowerShell and SSH. Port forwarding is limited to the local machine.
- **Monitoring.** Zabbix 7 and Agent 2 collect server metrics. PostgreSQL 16 stores historical data. Nginx and PHP-FPM serve the web interface.
- **Branch office.** A Linux *network namespace* with its own routes and interfaces connects to the monitoring server through a *veth* pair. Two systemd units set up the network and start the HTTP service at boot.

The branch configuration includes the installed units, the startup script and the [network module](config/network.py) that creates and removes the virtual link. In the HTTP unit, `lab-user` replaces the local account name in both `User` and the home directory path. The validator called by `ExecStartPost` remains private.

## Validation results

| Area | Observed result |
|---|---|
| Data collection | 31 of 32 time series recorded at least two new samples in about 135 s. The remaining item, CPU count, discards unchanged values and has a daily heartbeat. |
| Operations | The startup check detected a clock issue even though the dashboard returned HTTP 200. After the adjustments, the VM completed three unassisted cold boots. |
| Incidents | Three web outages and one link outage on an isolated copy produced four problem events and four automatic recoveries. |
| Recovery | I imported an OVA into another VM and independently restored a PostgreSQL dump into an empty cluster. Both backups predate the final alert adjustment. |

## The branch in Zabbix

**Branch health.** In a check after the test, Branch Office 01 responded to ping with no packet loss. The web scenario completed its single step and returned HTTP 200.

![Branch Office 01 dashboard showing ICMP availability of 1, 0% packet loss, failed step 0 and HTTP status 200.](docs/capturas/tablero-sano.jpg)

**Final test history.** Filtering by branch shows all four resolved incidents. Each row includes the time of the problem event and its recovery.

![Four RESOLVED rows in Zabbix. Three show Web Service Down and one shows Network Down.](docs/capturas/incidentes-cerrados.jpg)

## Diagnostic case · Two HTTP outages in quick succession

The three practice tickets document the tests that preceded the final adjustment. A single web outage had generated two problem events. To reduce repeat alerts while preserving distinct incidents, I shifted the HTTP rule’s evaluation time back by ten seconds and kept the polling interval at thirty seconds.

![Two web outages with a single successful check between them. All seven pings succeeded, and each problem event has its own recovery.](docs/cronologia.png)

The first recovery occurred **27.674 s after the second outage began**. The calculation uses the original timestamps before rounding. A successful web check between the outages and the link between each problem event and its recovery distinguished two real incidents from the earlier duplicate.

[Problem events and recoveries](evidencias/incidentes.csv) · [Samples from the two outages](evidencias/muestras-par.csv) · [Boots](evidencias/arranques.csv)

## Local verification

The [verifier](pruebas/verificar.py) recalculates the timings and checks the consistency of the three CSV files. The [16 tests](pruebas/test_verificar.py) cover duplicate alerts, missing recoveries and clock failures. They require Python 3.10 or later and use only the standard library.

Run both commands from the repository root. On Linux and macOS, use `python3` instead of `python`.

```sh
python -B pruebas/verificar.py
python -B -m unittest discover -s pruebas -v
```

## Scope and authorship

The monitoring server and the branch share a VM. The measurements come from controlled tests with the host machine awake. The anonymized extracts let readers repeat the incident and boot analyses offline. The report documents the other project checks.

Personal project. I set up the base infrastructure by hand and used AI to help diagnose timing issues, develop and run scripts, verify results and prepare the documentation.

**Jeremías Debat** · [github.com/JeremiasDebat/noc-lab-zabbix](https://github.com/JeremiasDebat/noc-lab-zabbix) · [linkedin.com/in/jeremiasdebat](https://linkedin.com/in/jeremiasdebat)
