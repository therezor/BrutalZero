#!/bin/bash
# The build itself, inside the box that build.sh starts.
set -euo pipefail
VERSION=0.6.0
LZDOOM_COMMIT=4ce19a12164ebd6802b7fb2f94d700a6e736d0fb          # tag 3.88b
B=$PWD/build DL=$PWD/build/downloads DATA=$PWD/build/data; mkdir -p "$DL" "$DATA"

while read -r f sha url; do   # what the downloads are and where they come from: tools/sources
    if [ ! -f "$DL/$f" ]; then
        [ "$url" != - ] || { echo "Extermination Day is missing: get EDAY_VANILLA.17.zip from its page on ModDB and put it into ~/Downloads" >&2; exit 1; }
        echo "fetching $f"; curl -fsSL --retry 3 -o "$DL/$f.part" "$url"; mv "$DL/$f.part" "$DL/$f"
    fi
    echo "$sha  $DL/$f" | sha256sum -c --quiet || { echo "wrong checksum: $f" >&2; exit 1; }
done < tools/sources
bash tools/get_guns.sh "$DL/pb"

echo "== game data"
bash tools/make_data.sh all "$DL" "$DATA"

if [ "$1" = all ] || [ ! -x "$B/engine/lzdoom" ]; then
    rm -rf "$B/lzdoom-src" "$B/engine"
    git clone -q --branch 3.88b --depth 1 https://github.com/drfrag666/lzdoom.git "$B/lzdoom-src"
    git config --global --add safe.directory "$B/lzdoom-src"
    [ "$(git -C "$B/lzdoom-src" rev-parse HEAD)" = "$LZDOOM_COMMIT" ] || { echo "LZDoom's 3.88b tag moved" >&2; exit 1; }
    git -C "$B/lzdoom-src" apply "$PWD/engine/brutalzero.patch"
    bash engine/build_engine.sh "$B/lzdoom-src" "$B/engine" "$DATA" "$PWD/engine/training" "$PWD/packaging/brutalzero.ini"
fi

echo "== map trees and picture index"
bash tools/make_index.sh "$B/engine" "$DATA" "$B/index"
bash tools/make_index.sh "$B/engine" "$DATA" "$B/index-freedoom" freedoom

# package <file> <title>: the folder $D as a .deb
package() {
    install -m 755 packaging/brutalzero "$D/usr/share/APPLaunch/bin/brutalzero"; strip -o "$D/usr/lib/brutalzero/lzdoom" "$B/engine/lzdoom"
    sed "s/^Name=.*/Name=$2/" packaging/brutalzero.desktop > "$D/usr/share/APPLaunch/applications/brutalzero.desktop"
    cp "$B"/engine/{lzdoom,game_support}.pk3 "$D/usr/lib/brutalzero/"; cp "$DATA"/{brutalzero.pk3,freedoom2.wad} packaging/{brutalzero.ini,new_keys.awk} "$D/usr/share/brutalzero/"
    cp README.md engine/brutalzero.patch "$DATA/freedoom-COPYING.txt" packaging/copyright "$D/usr/share/doc/brutalzero/"
    find "$D" -type d -exec chmod 755 {} +; find "$D/usr" -type f ! -name lzdoom ! -path '*/bin/*' -exec chmod 644 {} +
    sed -i "s/@VERSION@/$VERSION/; s/@SIZE@/$(du -sk --apparent-size "$D/usr" | cut -f1)/" "$D/DEBIAN/control"
    dpkg-deb --root-owner-group -Zxz --build "$D" "$B/$1"; rm -rf "$D"
}
new() { D=$B/stage; rm -rf "$D"; mkdir -p "$D"/DEBIAN "$D"/usr/{lib/brutalzero,share/brutalzero,share/doc/brutalzero,share/APPLaunch/{bin,applications,share/images}}; }

echo "== package for your own device, with the music of the pack"
mods() { new; cp "packaging/$1" "$D/DEBIAN/control"; cp -r "$B"/index/{nodes,pictures.idx} "$D/usr/lib/brutalzero/"; cp "$DATA"/{maps.wad,bdlite.pk3,guns.pk3} "$D/usr/share/brutalzero/"; }
mods control; cp "$DATA"/{story.pk3,loading.565} "$D/usr/share/brutalzero/"; cp "$DATA/brutalzero.png" "$D/usr/share/APPLaunch/share/images/"
package "brutalzero_${VERSION}_arm64.deb" "Brutal Doom"

echo "== package for the store: the same game, without the music of other games (tools/store_story.py)"
mods control.store; cp "$DATA"/store/{story.pk3,loading.565} "$D/usr/share/brutalzero/"; cp "$DATA/drawn/brutalzero.png" "$D/usr/share/APPLaunch/share/images/"
mkdir -p "$B/store" "$B/light"; package "store/brutalzero_${VERSION}_arm64.deb" BrutalZero

echo "== light package: our code, the engine and Freedoom; the device fetches the rest (tools/setup)"
new; cp packaging/control.light "$D/DEBIAN/control"; cp -r "$B/index-freedoom/nodes" "$D/usr/lib/brutalzero/"
cp "$DATA"/{freedoom.pk3,recipe,drawn/loading.565} "$D/usr/share/brutalzero/"; cp "$DATA/drawn/brutalzero.png" "$D/usr/share/APPLaunch/share/images/"
mkdir -p "$D/usr/lib/brutalzero/tools/setup"; cp tools/{sources,get_guns.sh,make_data.sh,make_guns.py,gun_table.py,slim_bdlite.py,raw_art.py,pack_mod.py,cut_eday.py,hidden_rooms.py,model_sprites.py,tank_view.py,walker_view.py,make_screens.py,letters.py} "$D/usr/lib/brutalzero/tools/"
cp tools/setup/setup.py "$DATA/drawn/back.png" "$D/usr/lib/brutalzero/tools/setup/"
package "light/brutalzero_${VERSION}_arm64.deb" BrutalZero
ls -la "$B"/*.deb "$B"/store/*.deb "$B"/light/*.deb
