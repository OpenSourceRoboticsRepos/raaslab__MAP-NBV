#!/bin/bash
# Fig. 6 on 25 ShapeNet objects, CPU: run_demo.sh [shapenet [options of benchmark.py]]
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT_DIR:-$(mktemp -d)}
case "${1:-shapenet}" in
  shapenet)
    shift || true
    cd "$HERE/shapenet"
    if python3 benchmark.py --csv "$OUT/shapenet.csv" "$@"; then echo "[demo] RESULT: PASS"; else echo "[demo] RESULT: FAIL"; exit 1; fi ;;
  *) exec "$@" ;;
esac
