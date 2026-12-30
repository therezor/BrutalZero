#!/bin/bash
# get_guns.sh <dir>: fetch the gun pictures and sounds from Project Brutality, only the files that gun_table.py names.
# git checks every file against the pinned commit.
set -euo pipefail
T=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; cd "$1"
value() { python3 -I -c 'import re, sys; print(re.search(sys.argv[2] + r" = \"(.+?)\"", open(sys.argv[1]).read())[1])' "$T/gun_table.py" "$1"; }
COMMIT=$(value COMMIT)
[ -d .git ] || git init -q .
g() { git -c safe.directory='*' "$@"; }
g config remote.origin.url "$(value REPO)"; g config core.sparseCheckout true; g config core.sparseCheckoutCone false
g cat-file -e "$COMMIT^{commit}" 2> /dev/null || { echo "fetching Project Brutality's list of files"; g fetch -q --depth 1 --filter=blob:none origin "$COMMIT"; }
g ls-tree -r --name-only -z "$COMMIT" | tr '\0' '\n' > .git/all-files
python3 "$T/make_guns.py" files .git/all-files > .git/wanted
mkdir -p .git/info; cp .git/wanted .git/info/sparse-checkout
g checkout -qf "$COMMIT"; g sparse-checkout reapply
[ "$(g ls-files -t | grep -c '^H')" = "$(wc -l < .git/wanted)" ] || { echo "files are missing from Project Brutality" >&2; exit 1; }
