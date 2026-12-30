#!/bin/bash
# make_data.sh <downloads> <data dir>: everything the game reads, made from the downloaded packs
set -euo pipefail
DL=$1 OUT=$2 T=$(cd "$(dirname "$0")" && pwd) MOD=$(cd "$(dirname "$0")/../mod" && pwd); W=$(mktemp -d); mkdir -p "$OUT"
trap 'rm -rf "$W"' EXIT
one() { unzip -p -C "$DL/$1" "$2" > "$3"; }              # one <zip> <file in it> <where to>; names differ in case
one freedoom.zip '*/freedoom2.wad' "$W/freedoom2.wad"
one freedoom.zip '*/COPYING.txt'   "$OUT/freedoom-COPYING.txt"
one hoe.zip      '*hellonearthstarterpack.wad' "$W/hoe.wad"
one hoe.zip      '*brutalv20b.pk3' "$W/brutal.pk3"
python3 "$T/cut_levels.py" "$W/hoe.wad" "$OUT/maps.wad" "$W/art.wad"
python3 "$T/make_screens.py" "$W/art.wad" "$W/freedoom2.wad" "$DL/bdlite.pk3" "$OUT"
python3 "$T/pack_mod.py" "$MOD" "$W/brutal.pk3" "$OUT" "$W/mod.pk3"
python3 "$T/slim_bdlite.py" "$DL/bdlite.pk3" "$W/slim.pk3"
python3 "$T/raw_art.py" "$W/slim.pk3"      "$W/freedoom2.wad" "$OUT/bdlite.pk3" & a=$!
python3 "$T/raw_art.py" "$W/art.wad"       "$W/freedoom2.wad" "$OUT/art.wad" & b=$!
python3 "$T/raw_art.py" "$W/freedoom2.wad" "$W/freedoom2.wad" "$OUT/freedoom2.wad" & c=$!
python3 "$T/raw_art.py" "$W/mod.pk3"       "$W/freedoom2.wad" "$OUT/brutalzero.pk3"
wait $a; wait $b; wait $c
