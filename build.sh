#!/bin/bash
# Build build/brutalzero_<version>_arm64.deb. Needs Docker and about 15 minutes the first time.
#   ./build.sh            everything
#   ./build.sh package    reuse the engine that is already built
set -euo pipefail
cd "$(dirname "$0")"
docker build -q -t brutalzero-build engine > /dev/null
docker run --rm -v "$PWD":/src -w /src brutalzero-build bash tools/build_in_box.sh "${1:-all}"
