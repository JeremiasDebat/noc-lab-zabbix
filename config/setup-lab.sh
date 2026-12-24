#!/usr/bin/env bash
# Staged for cold start only. Must be installed in a root-owned directory.
set -eu
[[ $# == 1 && $1 == --apply ]] || { echo 'Sin cambios. Requiere revisión y --apply.' >&2; exit 2; }
exec /usr/bin/python3 -I /usr/local/lib/noc-lab/network.py setup
