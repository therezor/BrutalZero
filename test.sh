#!/bin/bash
# Install the newest package in two clean Debian 13 arm64 boxes, as a normal user: one starts every level and tries guns, keys
# and vehicles, the other plays network games.
set -uo pipefail
cd "$(dirname "$0")"
box() { docker run --rm --platform linux/arm64 -v "$PWD/build":/deb:ro -v "$PWD/tools":/tools:ro debian:trixie bash /tools/test_in_box.sh "$@"; }
net=$(mktemp); trap 'rm -f "$net"' EXIT
box net > "$net" 2>&1 & other=$!
box; bad=$?
wait $other || bad=1
echo "network games:"; cat "$net"; exit $bad
