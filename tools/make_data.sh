#!/bin/bash
# make_data.sh <step> <downloads> <data dir> [name of the game]: what the game reads, made from the downloaded packs.
# The CardputerZero makes the steps guns, bdlite and levels itself when the package has none of it (tools/setup).
#   ours      brutalzero.pk3, freedoom2.wad, freedoom.pk3: our code and Freedoom, free to pass on. Needs the gun pictures' names
#   guns      guns.pk3: pictures and sounds from Project Brutality
#   bdlite    bdlite.pk3: BDLite, lighter
#   levels    maps.wad, story.pk3 and the pictures of the title: Extermination Day
#   store     store/: what the store's package has in place of the full one's (store_story.py). Needs the other steps first
#   all
set -euo pipefail
STEP=$1 DL=$2 OUT=$3 NAME=${4:-Brutal Doom} T=$(cd "$(dirname "$0")" && pwd) MOD=$(cd "$(dirname "$0")/.." && pwd)/mod; mkdir -p "$OUT"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; export TMPDIR=$W PYTHONDONTWRITEBYTECODE=1
IWAD=$OUT/freedoom2.wad; [ -z "${BZIWAD:-}" ] || IWAD=$BZIWAD                    # Freedoom as it ships, or as we made it: the same for all steps
guns() {
    python3 "$T/make_guns.py" make "$DL/pb" "$W/guns"
    if [ "${1:-}" = text ]; then mkdir -p "$W/text"; mv "$W/guns/GUNS" "$W/text/GUNS"; mv "$W/guns/SNDINFO" "$W/text/SNDINFO"; else rm "$W/guns/GUNS" "$W/guns/SNDINFO"; fi
    python3 "$T/pack_mod.py" "$W/guns.pk3" "$W/guns"; rm -rf "$W/guns"
    python3 "$T/raw_art.py" "$W/guns.pk3" "$IWAD" "$OUT/guns.pk3"; rm "$W/guns.pk3"
}
bdlite() {
    python3 "$T/slim_bdlite.py" "$DL/bdlite.pk3" "$W/slim.pk3"
    python3 "$T/raw_art.py" "$W/slim.pk3" "$IWAD" "$OUT/bdlite.pk3"; rm "$W/slim.pk3"
}
levels() {
    mkdir -p "$W/title"; python3 "$T/make_screens.py" "$DL/eday17.zip" "$IWAD" "$DL/bdlite.pk3" "$W/title" "$NAME"
    python3 -I "$T/cut_eday.py" "$DL/eday17.zip" "$DL/bdlite.pk3" "$IWAD" "$W/maps.wad" "$W/story.pk3" "$W/title"
    python3 "$T/raw_art.py" "$W/story.pk3" "$IWAD" "$OUT/story.pk3"; mv "$W/maps.wad" "$W/title/loading.565" "$W/title/brutalzero.png" "$OUT/"; rm "$W/story.pk3"
}
ours() {  # with the texts that guns left behind
    python3 -I -c 'import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
for end, to in zip(("/freedoom2.wad", "/COPYING.txt"), sys.argv[2:]): open(to, "wb").write(z.read(next(n for n in z.namelist() if n.endswith(end))))' "$DL/freedoom.zip" "$W/f.wad" "$OUT/freedoom-COPYING.txt"
    python3 "$T/raw_art.py" "$W/f.wad" "$W/f.wad" "$OUT/freedoom2.wad"; rm "$W/f.wad"
}
code() {
    python3 "$T/pack_mod.py" "$W/mod.pk3" "$MOD" "$W/text" letters; python3 "$T/raw_art.py" "$W/mod.pk3" "$IWAD" "$OUT/brutalzero.pk3"
    mkdir -p "$W/drawn" "$OUT/drawn"; python3 "$T/make_screens.py" - "$IWAD" - "$W/drawn" BrutalZero; cp "$W/drawn/"{loading.565,brutalzero.png,back.png} "$OUT/drawn/"
    python3 "$T/pack_mod.py" "$OUT/freedoom.pk3" "$MOD-freedoom" "graphics/TITLEPIC.png=$W/drawn/TITLEPIC.png" "graphics/M_DOOM.png=$W/drawn/M_DOOM.png"
}
store() {
    mkdir -p "$W/store" "$OUT/store"; python3 "$T/make_screens.py" "$DL/eday17.zip" "$IWAD" "$DL/bdlite.pk3" "$W/store" BrutalZero
    python3 "$T/store_story.py" "$OUT/story.pk3" "$IWAD" "$W/store" "$OUT/store/story.pk3"; mv "$W/store/loading.565" "$OUT/store/"
}
case $STEP in
    guns|bdlite|levels|store) $STEP;;
    all) ours; guns text; code & c=$!; bdlite & b=$!; levels; wait $c; wait $b; store
python3 -I - "$OUT" <<'P'
# A picture of ours with the name of another pack's would show up in its place: a gun instead of a burnt body.
import os, struct, sys, zipfile
def names(p):
    if p.endswith(".pk3"): return {os.path.basename(n)[:4].upper() for n in zipfile.ZipFile(p).namelist() if n.lower().startswith("sprites/") and n[-1] != "/"}
    d = open(p, "rb").read(); n, at = struct.unpack("<ii", d[4:12]); return {d[at + 16 * i + 8:at + 16 * i + 12].decode("latin1").upper() for i in range(n)}
ours = names(sys.argv[1] + "/guns.pk3"); both = {n: f for f in ("bdlite.pk3", "story.pk3", "freedoom2.wad") for n in ours & names(f"{sys.argv[1]}/{f}")}
sys.exit(f"picture names used twice: {both}" if both or not ours else 0)
P
    # what each part was made with: a part made by other scripts has to be made again
    hash() { (cd "$T"; cat "$@") | sha256sum | cut -c1-16; }
    { echo "guns $(hash make_guns.py gun_table.py slim_bdlite.py raw_art.py)"; echo "bdlite $(hash slim_bdlite.py raw_art.py)"
      echo "levels $(hash cut_eday.py hidden_rooms.py model_sprites.py tank_view.py walker_view.py make_screens.py letters.py slim_bdlite.py raw_art.py)"; } > "$OUT/recipe";;
    *) echo "no step $STEP" >&2; exit 1;;
esac
