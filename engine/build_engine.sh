#!/bin/bash
# Build the patched LZDoom with profile-guided optimisation. Runs in the build box, from build.sh.
#   1. an instrumented build  2. play the recorded fights with it  3. the real build, using what it learnt
# LTO stays off: LZDoom's class tables depend on link order, and it crashes at start with LTO.
set -euo pipefail
SRC=$1 OUT=$2 DATA=$3 TRAIN=$4 INI=$5
CFLAGS_BASE="-mcpu=cortex-a53 -w -std=gnu11"
CXXFLAGS_BASE="-mcpu=cortex-a53 -fpermissive -w -include cstdint -include stdexcept"

configure() {
    cmake -G Ninja "$SRC" -DCMAKE_BUILD_TYPE=Release -DNO_GTK=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
        -DCMAKE_C_FLAGS="$CFLAGS_BASE $1" -DCMAKE_CXX_FLAGS="$CXXFLAGS_BASE $1" -DCMAKE_EXE_LINKER_FLAGS="${2:-}" > cmake.log
}
mkdir -p "$OUT"; cd "$OUT"

echo "== 1/3 instrumented build"
configure "-fprofile-generate -fprofile-update=prefer-atomic" "-fprofile-generate"
ninja > ninja.log || { grep -E "error" ninja.log | head; exit 1; }

echo "== 2/3 training on recorded fights"
find . -name '*.gcda' -delete
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null
train() {  # train <recording> <campaign pk3s...>
    local home; home=$(mktemp -d); local demo=$1; shift
    cp "$INI" "$home/c.ini"    # the settings that ship, OPL music included
    # A timed demo always ends in "fatal error" with the result as its text, so the exit code says nothing.
    HOME=$home timeout 300 ./lzdoom -iwad "$DATA/freedoom2.wad" -config "$home/c.ini" -width 320 -height 170 -noautoload -nostartup \
        +vid_forcesurface 1 +vid_renderer 0 +fullscreen 0 +vid_maxfps 0 +cl_capfps 1 +cl_maxdecals 64 \
        +r_multithreaded 1 +r_scene_multithreaded 4 -timedemo "$TRAIN/$demo.lmp" -file "$@" > "$home/log" 2>&1 || true
    grep -a "timed [0-9]* gametics" "$home/log" || { echo "training on $demo failed:"; tail -5 "$home/log"; return 1; }
}
M=$DATA/maps B="$DATA/bdlite.pk3 $DATA/brutalzero.pk3"; pids=()
# shellcheck disable=SC2086
{ train west2 "$M/fistful.wad" $B "$DATA/west.pk3" "$DATA/west-sprites.wad" & pids+=($!)
  train a51 "$M/area51.wad" $B "$DATA/area51.pk3" & pids+=($!)
  train park "$M/darkcvnt.wad" "$M/doomcity.wad" $B "$DATA/city.pk3" & pids+=($!); }
for p in "${pids[@]}"; do wait "$p"; done
echo "profiles: $(find . -name '*.gcda' | wc -l)"

echo "== 3/3 optimised build"
configure "-fprofile-use -fprofile-correction -fprofile-partial-training -Wno-missing-profile"
ninja > ninja.log || { grep -E "error" ninja.log | head; exit 1; }
