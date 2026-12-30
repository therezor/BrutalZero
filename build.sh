#!/bin/bash
# Build build/brutalzero_<version>_arm64.deb. Needs Docker and about 15 minutes the first time.
#   ./build.sh            everything
#   ./build.sh package    reuse the engine that is already built
set -euo pipefail
cd "$(dirname "$0")"
# ModDB hands out its files to people only, so this one you fetch yourself.
E=build/downloads/eday17.zip; mkdir -p build/downloads
[ -f "$E" ] || cp ~/Downloads/EDAY_VANILLA.17.zip "$E" 2>/dev/null || { echo "Get EDAY_VANILLA.17.zip (Extermination Day, the version for other mods) from ModDB and put it into ~/Downloads" >&2; exit 1; }
docker build -q -t brutalzero-build engine > /dev/null
docker run --rm -v "$PWD":/src -w /src brutalzero-build bash tools/build_in_box.sh "${1:-all}"
