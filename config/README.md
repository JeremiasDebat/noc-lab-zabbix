# Branch service configuration

| File | Installed path | Role |
|---|---|---|
| [noc-sede-net.service](noc-sede-net.service) | `/etc/systemd/system/noc-sede-net.service` | Creates the network before HTTP starts. |
| [sede-http.service](sede-http.service) | `/etc/systemd/system/sede-http.service` | Serves the branch page inside the `sede` namespace. |
| [setup-lab.sh](setup-lab.sh) | `/usr/local/lib/noc-lab/setup-lab.sh` | Calls the network module in setup mode. |
| [network.py](network.py) | `/usr/local/lib/noc-lab/network.py` | Creates the namespace and veth pair, then assigns the /30 addresses. Cleanup checks the recorded network identity before removing the namespace. |

The HTTP unit uses `lab-user` as a placeholder for the service account and its home directory. The lab also requires the branch page under `/home/lab-user/noc-lab/sede-web/` and the private `/usr/local/lib/noc-lab/validate-lab.sh` script for `ExecStartPost`. Both are outside this repository.

## Enable and verify

On the configured Ubuntu VM, enable only the HTTP unit. It pulls in the static network unit at boot.

```sh
sudo systemctl enable sede-http.service
systemctl is-enabled sede-http.service
```

After boot, check both units and run the lab validator.

```sh
systemctl show noc-sede-net.service sede-http.service -p Id -p UnitFileState -p ActiveState -p SubState -p FragmentPath
bash /usr/local/lib/noc-lab/validate-lab.sh
```

The network unit should be `active (exited)` and the HTTP unit `active (running)`. The validator checks connectivity and web content.
