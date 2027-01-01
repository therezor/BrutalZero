#!/bin/bash
# make_index.sh <engine dir> <data dir> <out dir> [freedoom]: for the levels of the story, or those of Freedoom, let the engine write down what it would otherwise work out on
# every start: the search tree of each map (nodes/) and the size of each picture (pictures.idx)
set -euo pipefail
E=$1 D=$2 O=$3 FROM=$2/maps.wad; FILES=("$D"/{maps.wad,bdlite.pk3,guns.pk3,story.pk3,brutalzero.pk3})
[ "${4:-}" != freedoom ] || { FROM=$D/freedoom2.wad; FILES=("$D"/{bdlite.pk3,guns.pk3,brutalzero.pk3,freedoom.pk3}); }; mkdir -p "$O/nodes"; rm -f "$O"/nodes/* "$O/pictures.idx" "$E/pictures.idx"; [ "$E" = "$O" ] || rm -rf "$E/nodes"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null
MAPS=$(python3 -c 'import struct,sys; d=open(sys.argv[1],"rb").read(); n,o=struct.unpack("<ii",d[4:12]); L=[d[o+16*i+8:o+16*i+16].rstrip(b"\0").decode() for i in range(n)]; print(*[x for x in L if x.startswith("MAP") and x[3:].isdigit()])' "$FROM")
one() { local h; h=$(mktemp -d); echo "wait 2; quit" > "$h/q.cfg"
    (cd "$E" && HOME=$h BZMAKEINDEX="$h/pictures.idx" timeout 100 ./lzdoom -iwad "$D/freedoom2.wad" -config "$h/c.ini" -width 320 -height 170 \
        -noautoload -nostartup -nosound +vid_forcesurface 1 +vid_renderer 0 +fullscreen 0 +gl_cachenodes 1 +gl_cachetime 0 \
        -file "${FILES[@]}" +map "$1" +exec "$h/q.cfg" > "$h/log" 2>&1) || true
    local f; f=$(find "$h" -iname "$1.gzc" | head -1); [ -n "$f" ] || { echo "no nodes for $1" >&2; tail -3 "$h/log" >&2; return 1; }
    cp "$f" "$O/nodes/$1.gzc"; [ "$1" != "${MAPS%% *}" ] || cp "$h/pictures.idx" "$O/pictures.idx.new"; rm -rf "$h"; }
pids=(); for m in $MAPS; do
    one "$m" & pids+=($!); if [ ${#pids[@]} = 4 ]; then for p in "${pids[@]}"; do wait "$p"; done; pids=(); fi; done
for p in "${pids[@]}"; do wait "$p"; done; mv "$O/pictures.idx.new" "$O/pictures.idx"
echo "$(find "$O/nodes" -name '*.gzc' | wc -l) search trees, $(( ($(stat -c %s "$O/pictures.idx") - 4) / 32 )) pictures in the index"
