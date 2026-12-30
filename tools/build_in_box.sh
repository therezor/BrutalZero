#!/bin/bash
# The build itself, inside the box that build.sh starts.
set -euo pipefail
VERSION=0.1.0
LZDOOM_COMMIT=4ce19a12164ebd6802b7fb2f94d700a6e736d0fb          # tag 3.88b
IDGAMES=https://youfailit.net/pub/idgames/levels/doom2
B=$PWD/build DL=$PWD/build/downloads DATA=$PWD/build/data; mkdir -p "$DL" "$DATA/maps"

get() {  # get <file> <sha256> <url>
    [ -f "$DL/$1" ] || { echo "fetching $1"; curl -fsSL --retry 3 -o "$DL/$1.part" "$3"; mv "$DL/$1.part" "$DL/$1"; }
    echo "$2  $DL/$1" | sha256sum -c --quiet || { echo "wrong checksum: $1" >&2; exit 1; }
}
get bdlite.pk3   6e70a86175c571c07ab2db242600da4aef73ff084743ebcf500f0f8f8cfedc51 https://github.com/davidxn/BDLite/releases/download/v1.2/bdlite.pk3
get fistful3.zip 146ab885243f4ef88c292217f568010f130935a8f98658965411de120a0ad90b $IDGAMES/d-f/fistful3.zip
get area51.zip   decfff5bf98df7414048b45b27d5301eeb8fa8d95664ec24be82cfb3b8135dcb $IDGAMES/a-c/area51.zip
get doomcity.zip adc058693cd703bcd313754a87c6a908a5db438eae9b7b2d0857c7538d1e55c2 $IDGAMES/d-f/doomcity.zip
get darkcvnt.zip ab74e6b7deff74bb4eca5ce8681f9db2d060f2cd478566cd6d7f5f9f7a28ff91 $IDGAMES/d-f/darkcvnt.zip
get freedoom.zip 3f9b264f3e3ce503b4fb7f6bdcb1f419d93c7b546f4df3e874dd878db9688f59 https://github.com/freedoom/freedoom/releases/download/v0.13.0/freedoom-0.13.0.zip

echo "== game data"
one() { unzip -p -C "$DL/$1" "$2" > "$3"; }              # one <zip> <file in it> <where to>; names differ in case
one freedoom.zip '*/freedoom2.wad' "$DATA/freedoom2.wad"
one freedoom.zip '*/COPYING.txt'   "$DATA/freedoom-COPYING.txt"
for m in fistful3:fistful area51:area51 doomcity:doomcity darkcvnt:darkcvnt; do
    one "${m%:*}.zip" "${m#*:}.wad" "$DATA/maps/${m#*:}.wad"; one "${m%:*}.zip" "${m#*:}.txt" "$DATA/maps/${m#*:}.txt"
done
[ "$DATA/bdlite.pk3" -nt tools/slim_bdlite.py ] || python3 -I tools/slim_bdlite.py "$DL/bdlite.pk3" "$DATA/bdlite.pk3"
python3 -I tools/pack_mod.py mod "$DATA"
python3 -I tools/make_west.py "$DATA/maps/fistful.wad" "$DATA/freedoom2.wad" "$DATA/west-sprites.wad"

if [ "$1" != package ] || [ ! -x "$B/engine/lzdoom" ]; then
    rm -rf "$B/lzdoom-src" "$B/engine"
    git clone -q --branch 3.88b --depth 1 https://github.com/drfrag666/lzdoom.git "$B/lzdoom-src"
    git config --global --add safe.directory "$B/lzdoom-src"
    [ "$(git -C "$B/lzdoom-src" rev-parse HEAD)" = "$LZDOOM_COMMIT" ] || { echo "LZDoom's 3.88b tag moved" >&2; exit 1; }
    git -C "$B/lzdoom-src" apply "$PWD/engine/brutalzero.patch"
    bash engine/build_engine.sh "$B/lzdoom-src" "$B/engine" "$DATA" "$PWD/engine/training" "$PWD/packaging/brutalzero.ini"
fi

echo "== package"
D=$B/stage; rm -rf "$D"; mkdir -p "$D"/DEBIAN "$D"/usr/{lib/brutalzero,share/brutalzero,share/doc/brutalzero,share/APPLaunch/{bin,applications,share/images}}
strip -o "$D/usr/lib/brutalzero/lzdoom" "$B/engine/lzdoom"
cp "$B"/engine/{lzdoom,game_support}.pk3 "$D/usr/lib/brutalzero/"
cp -r "$DATA"/{maps,freedoom2.wad,bdlite.pk3,brutalzero.pk3,west.pk3,area51.pk3,city.pk3,west-sprites.wad} packaging/brutalzero.ini "$D/usr/share/brutalzero/"
install -m 755 packaging/brutalzero "$D/usr/share/APPLaunch/bin/brutalzero"
cp packaging/applications/*.desktop "$D/usr/share/APPLaunch/applications/"
cp packaging/icons/*.png "$D/usr/share/APPLaunch/share/images/"
cp README.md engine/brutalzero.patch "$DATA/freedoom-COPYING.txt" "$D/usr/share/doc/brutalzero/"
SIZE=$(du -sk "$D/usr" | cut -f1)
sed "s/@VERSION@/$VERSION/; s/@SIZE@/$SIZE/" packaging/control > "$D/DEBIAN/control"
find "$D" -type d -exec chmod 755 {} +; find "$D/usr/share/brutalzero" "$D/usr/share/doc" -type f -exec chmod 644 {} +
dpkg-deb --root-owner-group -Zxz --build "$D" "$B/brutalzero_${VERSION}_arm64.deb"
rm -rf "$D"; ls -la "$B"/*.deb
