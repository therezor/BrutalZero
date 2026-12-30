#!/bin/bash
# make_data.sh <downloads> <data dir>: everything the game reads, made from the downloaded packs
set -euo pipefail
DL=$1 OUT=$2 T=$(cd "$(dirname "$0")" && pwd) MOD=$(cd "$(dirname "$0")/../mod" && pwd); W=$(mktemp -d); mkdir -p "$OUT"
trap 'rm -rf "$W"' EXIT
one() { unzip -p -C "$DL/$1" "$2" > "$3"; }              # one <zip> <file in it> <where to>; names differ in case
one freedoom.zip '*/freedoom2.wad' "$W/freedoom2.wad"
one freedoom.zip '*/COPYING.txt'   "$OUT/freedoom-COPYING.txt"
one hoe.zip      '*hellonearthstarterpack.wad' "$W/hoe.wad"
python3 "$T/cut_levels.py" "$W/hoe.wad" "$OUT/maps.wad" "$W/art.wad"
python3 "$T/make_screens.py" "$W/art.wad" "$W/freedoom2.wad" "$DL/bdlite.pk3" "$OUT"
python3 "$T/make_guns.py" make "$DL/pb" "$W/guns"
python3 "$T/pack_mod.py" "$MOD" "$W/guns" "$OUT" "$W/mod.pk3"
python3 "$T/slim_bdlite.py" "$DL/bdlite.pk3" "$W/slim.pk3"
python3 "$T/raw_art.py" "$W/slim.pk3"      "$W/freedoom2.wad" "$OUT/bdlite.pk3" & a=$!
python3 "$T/raw_art.py" "$W/art.wad"       "$W/freedoom2.wad" "$OUT/art.wad" & b=$!
python3 "$T/raw_art.py" "$W/freedoom2.wad" "$W/freedoom2.wad" "$OUT/freedoom2.wad" & c=$!
python3 "$T/raw_art.py" "$W/mod.pk3"       "$W/freedoom2.wad" "$OUT/brutalzero.pk3"
wait $a; wait $b; wait $c
python3 -I - "$OUT" <<'P'
# A picture of ours with the name of another pack's would show up in its place: a gun instead of a burnt body.
import os, struct, sys, zipfile
def names(p):
    if p.endswith(".pk3"): return {os.path.basename(n)[:4].upper() for n in zipfile.ZipFile(p).namelist() if n.lower().startswith("sprites/") and n[-1] != "/"}
    d = open(p, "rb").read(); n, at = struct.unpack("<ii", d[4:12]); return {d[at + 16 * i + 8:at + 16 * i + 12].decode("latin1").upper() for i in range(n)}
ours = names(sys.argv[1] + "/brutalzero.pk3"); both = {n: f for f in ("bdlite.pk3", "art.wad", "freedoom2.wad") for n in ours & names(f"{sys.argv[1]}/{f}")}
sys.exit(f"picture names used twice: {both}" if both or not ours else 0)
P
