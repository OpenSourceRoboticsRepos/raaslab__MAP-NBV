#!/bin/bash
# Download the demo data (about 0.4 GB) into a folder: fetch_data.sh <data>
set -eo pipefail
OUT=${1:?usage: fetch_data.sh <data>}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/shapenet_pc"
get() { curl -fL --retry 10 --retry-delay 5 -C - -o "$2" "$1"; }

# PoinTr-C weights, linked from the authors' Pred-NBV project page
[ -f "$OUT/PoinTr_C_final.pth" ] || get https://obj.umiacs.umd.edu/publicdata/PoinTr_C_final.pth "$OUT/PoinTr_C_final.pth"

# 25 ShapeNet-55 point clouds of the PoinTr test split, from a public mirror of about 10,000 of them
# (the PoinTr authors' Google Drive file was over its download quota on 2026-12-23)
cp "$HERE/shapenet/objects.txt" "$OUT/objects.txt"
BASE=https://huggingface.co/datasets/sayakpaul/ShapeNet-55/resolve/310702922da52e7d74845ec81f73235d2544598d/shapenet_pc
while read -r _ name; do
  [ -f "$OUT/shapenet_pc/$name" ] || get "$BASE/$name" "$OUT/shapenet_pc/$name"
done < "$OUT/objects.txt"
(cd "$OUT/shapenet_pc" && sha256sum --quiet -c "$HERE/shapenet/objects.sha256")

echo "data ready in $OUT"
