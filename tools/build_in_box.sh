#!/bin/bash
# The build itself, inside the box that build.sh starts.
set -euo pipefail
VERSION=0.3.0
LZDOOM_COMMIT=4ce19a12164ebd6802b7fb2f94d700a6e736d0fb          # tag 3.88b
B=$PWD/build DL=$PWD/build/downloads DATA=$PWD/build/data; mkdir -p "$DL" "$DATA"

get() {  # get <file> <sha256> <url>
    [ -f "$DL/$1" ] || { echo "fetching $1"; curl -fsSL --retry 3 -o "$DL/$1.part" "$3"; mv "$DL/$1.part" "$DL/$1"; }
    echo "$2  $DL/$1" | sha256sum -c --quiet || { echo "wrong checksum: $1" >&2; exit 1; }
}
get bdlite.pk3   6e70a86175c571c07ab2db242600da4aef73ff084743ebcf500f0f8f8cfedc51 https://github.com/davidxn/BDLite/releases/download/v1.2/bdlite.pk3
get hoe.zip      9b95c0e4e568db12881b9ded3aeadc9e3f685f0a19d6238ec68cb0f07a0c3c53 https://archive.org/download/brutal-doom-20b-hell-on-earth-starter-pack/Brutal_Doom_20b_Hell_on_Earth_Starter_Pack.zip
get freedoom.zip 3f9b264f3e3ce503b4fb7f6bdcb1f419d93c7b546f4df3e874dd878db9688f59 https://github.com/freedoom/freedoom/releases/download/v0.13.0/freedoom-0.13.0.zip
bash tools/get_guns.sh "$DL/pb"

echo "== game data"
bash tools/make_data.sh "$DL" "$DATA"

if [ "$1" != package ] || [ ! -x "$B/engine/lzdoom" ]; then
    rm -rf "$B/lzdoom-src" "$B/engine"
    git clone -q --branch 3.88b --depth 1 https://github.com/drfrag666/lzdoom.git "$B/lzdoom-src"
    git config --global --add safe.directory "$B/lzdoom-src"
    [ "$(git -C "$B/lzdoom-src" rev-parse HEAD)" = "$LZDOOM_COMMIT" ] || { echo "LZDoom's 3.88b tag moved" >&2; exit 1; }
    git -C "$B/lzdoom-src" apply "$PWD/engine/brutalzero.patch"
    bash engine/build_engine.sh "$B/lzdoom-src" "$B/engine" "$DATA" "$PWD/engine/training" "$PWD/packaging/brutalzero.ini"
fi

echo "== map trees and picture index"
bash tools/make_index.sh "$B/engine" "$DATA" "$B/index"

echo "== package"
D=$B/stage; rm -rf "$D"; mkdir -p "$D"/DEBIAN "$D"/usr/{lib/brutalzero,share/brutalzero,share/doc/brutalzero,share/APPLaunch/{bin,applications,share/images}}
strip -o "$D/usr/lib/brutalzero/lzdoom" "$B/engine/lzdoom"
cp -r "$B"/engine/{lzdoom,game_support}.pk3 "$B"/index/{nodes,pictures.idx} "$D/usr/lib/brutalzero/"
cp "$DATA"/{maps.wad,art.wad,bdlite.pk3,brutalzero.pk3,freedoom2.wad,loading.565} packaging/{brutalzero.ini,new_keys.awk} "$D/usr/share/brutalzero/"
install -m 755 packaging/brutalzero "$D/usr/share/APPLaunch/bin/brutalzero"
cp packaging/brutalzero.desktop "$D/usr/share/APPLaunch/applications/"
cp "$DATA/brutalzero.png" "$D/usr/share/APPLaunch/share/images/"
cp README.md engine/brutalzero.patch "$DATA/freedoom-COPYING.txt" "$D/usr/share/doc/brutalzero/"
SIZE=$(du -sk "$D/usr" | cut -f1)
sed "s/@VERSION@/$VERSION/; s/@SIZE@/$SIZE/" packaging/control > "$D/DEBIAN/control"
find "$D" -type d -exec chmod 755 {} +; find "$D/usr/share/brutalzero" "$D/usr/share/doc" "$D/usr/lib/brutalzero/nodes" "$D"/usr/lib/brutalzero/*.{pk3,idx} -type f -exec chmod 644 {} +
dpkg-deb --root-owner-group -Zxz --build "$D" "$B/brutalzero_${VERSION}_arm64.deb"
rm -rf "$D"; ls -la "$B"/*.deb
