#!/bin/bash
# Install the newest package in a clean Debian 13 arm64 box and start every level in it as a normal user.
set -euo pipefail
cd "$(dirname "$0")"
docker run --rm --platform linux/arm64 -v "$PWD/build":/deb:ro -v "$PWD/tools":/tools:ro debian:trixie bash /tools/test_in_box.sh
