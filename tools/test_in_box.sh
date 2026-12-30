#!/bin/bash
# Runs inside the clean box that test.sh starts.
set -uo pipefail
bad=0; ok() { echo "ok    $*"; }; no() { echo "FAIL  $*"; bad=1; }
DEB=$(ls -t /deb/*.deb 2>/dev/null | head -1); [ -f "$DEB" ] || { echo "FAIL  no package in build/, run ./build.sh first"; exit 1; }; echo "testing $DEB"
apt-get update -qq && apt-get install -y -qq --no-install-recommends "$DEB" > /tmp/apt.log 2>&1 && ok "installs with its dependencies" || { no "install"; tail /tmp/apt.log; exit 1; }
[ -x /usr/lib/brutalzero/lzdoom ] || { no "no engine in the package"; exit 1; }
missing=$(ldd /usr/lib/brutalzero/lzdoom | grep "not found"); [ -z "$missing" ] && ok "all libraries found" || no "$missing"
R=/usr/share/APPLaunch
for d in $R/applications/brutalzero-*.desktop; do
    e=$(sed -n 's/^Exec=//p' "$d"); i=$(sed -n 's/^Icon=//p' "$d"); n=$(sed -n 's/^Name=//p' "$d")
    case $e in /*) ;; *) no "$n: Exec is not an absolute path";; esac
    case $e in *[\|\&\;\<\>\$\`\\]*) no "$n: Exec has a character the launcher refuses";; esac
    [ -x "${e%% *}" ] || no "$n: ${e%% *} is not executable"
    [ -f "$R/$i" ] || no "$n: no icon at $R/$i"
done
for g in west area51 city; do useradd -m "t-$g"; done; echo 'wait 200; quit' > /tmp/play.cfg
play() {  # play <game> <first map name>: open the game, start map 1, run 5 s of it, quit
    local l=/tmp/$1.log
    su "t-$1" -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null BZLOG=/tmp/$1.frames timeout 60 $R/bin/brutalzero $1 +map map01 +exec /tmp/play.cfg" > "$l" 2>&1
    echo "$?" > /tmp/$1.code
}
for g in west area51 city; do play $g & done; wait
for g in west area51 city; do
    f=$(wc -l < /tmp/$g.frames 2>/dev/null || echo 0)
    grep -aiE "script error|unknown|could not|couldn't|fatal|segmentation|invalid" /tmp/$g.log | grep -av fluid | head -5
    grep -aqi "map01 - " /tmp/$g.log && [ "$f" -ge 150 ] && ok "$g: $(grep -ai 'map01 - ' /tmp/$g.log | head -1 | tr -d '\r'), $f frames drawn, exit $(cat /tmp/$g.code)" || { no "$g: $f frames"; tail -5 /tmp/$g.log; }
done
for g in west area51 city; do [ -f "/home/t-$g/.local/share/brutalzero/brutalzero.ini" ] || no "$g: no settings written"; done
apt-get remove -y -qq brutalzero > /dev/null 2>&1; [ ! -e /usr/lib/brutalzero ] && ls $R/applications/brutalzero-* > /dev/null 2>&1 && no "files left after removal" || ok "removes cleanly"
exit $bad
