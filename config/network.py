"""Manage only the lab-created pair. Ubuntu, iproute2, dedicated VM."""
import fcntl
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import sys

NS = "sede"
HOST, PEER = "veth-noc", "veth-sede"
NET = ipaddress.ip_network("10.77.20.0/30")
MOUNT = Path("/run/netns/sede")
STAMP = Path("/run/noc-sede-net.v1.json")
LOCK = Path("/run/noc-sede-net.v1.lock")


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def ip(*args):
    return subprocess.run(
        ["/usr/sbin/ip", *args], check=True, text=True, stdout=subprocess.PIPE,
        env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}, timeout=5
    ).stdout.strip()


def read(*args):
    return json.loads(ip("-j", *args))


def identity():
    st = MOUNT.stat()
    host, = read("-d", "link", "show", "dev", HOST)
    peers = {link["ifname"]: link for link in read("-n", NS, "-d", "link", "show")}
    require(set(peers) == {"lo", PEER}, "Interfaces inesperadas en sede")
    peer = peers[PEER]
    for a, b in [(host, peer), (peer, host)]:
        require(a["linkinfo"]["info_kind"] == "veth" and a["link_index"] == b["ifindex"],
                "No coincide el par veth")
    return [st.st_dev, st.st_ino, host["ifindex"], host["address"],
            peer["ifindex"], peer["address"]]


def check_addresses():
    for prefix, name, address in [((), HOST, "10.77.20.1"), (("-n", NS), PEER, "10.77.20.2")]:
        dev, = read(*prefix, "-4", "addr", "show", "dev", name)
        require("UP" in dev["flags"] and
                [(a["local"], a["prefixlen"]) for a in dev["addr_info"]] == [(address, 30)],
                "Estado o dirección inesperada en " + name)


def setup():
    if STAMP.exists():
        require(json.loads(STAMP.read_text()) == identity(), "Identidad distinta de la registrada")
        check_addresses()
        print("OK | Red gestionada ya presente. Sin cambios.")
        return
    require(not os.path.lexists(MOUNT) and
            NS not in {x.split()[0] for x in ip("netns", "list").splitlines() if x.strip()},
            "sede ya existe. Se conserva la configuración manual.")
    require(not {HOST, PEER}.intersection(x["ifname"] for x in read("link", "show")),
            "Ya existe una interfaz con ese nombre")
    for r in read("-4", "route", "show", "table", "all"):
        target = r.get("dst", "default")
        if target not in ("default", "0.0.0.0/0"):
            require(not NET.overlaps(ipaddress.ip_network(target, strict=False)),
                    "Ruta superpuesta con " + target)
    # No automatic deletion on failure. Leave any partial creation for inspection.
    ip("netns", "add", NS)
    ip("link", "add", HOST, "type", "veth", "peer", "name", PEER, "netns", NS)
    ip("addr", "add", "10.77.20.1/30", "dev", HOST)
    ip("-n", NS, "addr", "add", "10.77.20.2/30", "dev", PEER)
    ip("-n", NS, "link", "set", "lo", "up")
    ip("-n", NS, "link", "set", PEER, "up")
    ip("link", "set", HOST, "up")
    check_addresses()
    signature = identity()
    with STAMP.open("x") as stream:
        json.dump(signature, stream)
    print("OK | Red de sede creada y registrada para este arranque.")


def cleanup():
    require(STAMP.is_file() and not STAMP.is_symlink(), "Sin marca propia. Se conserva la red.")
    saved = json.loads(STAMP.read_text())
    require(saved == identity(), "No coincide la identidad de la red")
    check_addresses()
    require(not ip("netns", "pids", NS), "Hay procesos en sede. No se elimina.")
    require(saved == identity(), "Cambió el par veth")
    # Destroying the named namespace releases its veth pair if no other live refs exist.
    ip("netns", "delete", NS)
    require(not os.path.lexists(MOUNT) and HOST not in {x["ifname"] for x in read("link", "show")},
            "Se quitó el nombre pero queda una referencia. Revisar antes de continuar.")
    STAMP.unlink()
    print("OK | Red gestionada retirada.")


def main():
    require(os.geteuid() == 0, "Requiere privilegios de administrador")
    require(sys.argv[1:] in (["setup"], ["cleanup"]), "Acción no válida")
    os.umask(0o077)
    with LOCK.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        (setup if sys.argv[1] == "setup" else cleanup)()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"ERROR | {exc}. Revisar estado antes de repetir.")
