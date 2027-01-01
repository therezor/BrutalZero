#!/bin/bash
# Install the newest packages in clean Debian 13 arm64 boxes, as a normal user: one starts every level and tries guns, keys and
# vehicles, one plays network games, and one goes through the first start of the store's package (which fetches 55 MB).
set -uo pipefail
cd "$(dirname "$0")"
box() { docker run --rm --platform linux/arm64 -v "$PWD/build":/deb:ro -v "$PWD/tools":/tools:ro debian:trixie bash /tools/test_in_box.sh "$@"; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
box net > "$T/net" 2>&1 & net=$!
box store > "$T/store" 2>&1 & store=$!
box; bad=$?
wait $net || bad=1
echo "network games:"; cat "$T/net"
wait $store || bad=1
echo "package for the store:"; cat "$T/store"; exit $bad
