#!/bin/bash
# Runs inside the clean box that test.sh starts.
set -uo pipefail
bad=0; ok() { echo "ok    $*"; }; no() { echo "FAIL  $*"; bad=1; }
DEB=$(ls -t /deb/*.deb 2>/dev/null | head -1); [ -f "$DEB" ] || { echo "FAIL  no package in build/, run ./build.sh first"; exit 1; }; echo "testing $DEB"
apt-get update -qq && apt-get install -y -qq --no-install-recommends "$DEB" > /tmp/apt.log 2>&1 && ok "installs with its dependencies" || { no "install"; tail /tmp/apt.log; exit 1; }
missing=$(ldd /usr/lib/brutalzero/lzdoom | grep "not found"); [ -z "$missing" ] && ok "all libraries found" || no "$missing"
R=/usr/share/APPLaunch d=$R/applications/brutalzero.desktop
[ "$(ls $R/applications | wc -l)" = 1 ] && ok "one icon: $(sed -n 's/^Name=//p' $d)" || no "expected one icon, found: $(ls $R/applications)"
e=$(sed -n 's/^Exec=//p' $d); i=$(sed -n 's/^Icon=//p' $d)
case $e in /*) ;; *) no "Exec is not an absolute path";; esac
case $e in *[\|\&\;\<\>\$\`\\]*) no "Exec has a character the launcher refuses";; esac
[ -x "$e" ] || no "$e is not executable"; [ -f "$R/$i" ] || no "no icon at $R/$i"
[ "$(stat -c %s /usr/share/brutalzero/loading.565)" = 108800 ] && ok "loading picture is one screen" || no "loading picture has the wrong size"

MAPS=$(cd /usr/lib/brutalzero/nodes && ls | sed 's/\.gzc//' | tr A-Z a-z)
echo 'wait 150; quit' > /tmp/play.cfg
play() {  # play <map>: start the game on it as a normal user, run 4 s, quit
    useradd -m "t-$1"
    su "t-$1" -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null BZLOADLOG=1 BZLOG=/tmp/$1.frames timeout 80 $R/bin/brutalzero +map $1 +exec /tmp/play.cfg" > "/tmp/$1.log" 2>&1
    echo "$?" > "/tmp/$1.code"
}
n=0; for m in $MAPS; do play "$m" & n=$((n + 1)); [ $((n % 5)) = 0 ] && wait; done; wait
[ $n = 15 ] || no "$n levels, expected 15"
for m in $MAPS; do
    f=$(wc -l < "/tmp/$m.frames" 2>/dev/null || echo 0); l=/tmp/$m.log
    grep -aiE "script error|unknown (type|texture)|damaged|could not|couldn't|fatal|segmentation|invalid" "$l" | grep -av fluid | sort | uniq -c | head -5
    built=$(sed -n 's/^BZ *nodes built *\([0-9]*\) ms.*/\1/p' "$l"); ms=$(sed -n 's/^BZ level .* in \([0-9]*\) ms/\1/p' "$l")
    if grep -aqi "^$m - " "$l" && [ "$f" -ge 120 ]; then ok "$(grep -ai "^$m - " "$l" | head -1 | tr -d '\r'): loaded in ${ms:-?} ms (search tree ${built:-?} ms), $f frames, exit $(cat "/tmp/$m.code")"
    else no "$m: $f frames"; tail -5 "$l"; fi
done
[ -f /home/t-map11/.local/share/brutalzero/brutalzero.ini ] || no "no settings written"
su t-map11 -c "echo 'wait 40; quit' > ~/q.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +menu_main +exec ~/q.cfg" > /tmp/menu.log 2>&1; grep -aqi "unknown command" /tmp/menu.log && no "menu does not open at start" || ok "opens on the menu"
# What is on the panel, from the start to a new game begun on the menu. A plain file stands in for the panel.
cat > /tmp/panel.pl <<'P'
# panel.pl <file> <loading picture>: what the panel shows over time, one word for each kind of picture
my ($file, $pic) = @ARGV; my $load = do { local (@ARGV, $/) = $pic; <> }; my ($last, $kind, $n) = ('', '', 0);
while (-e $file) {
    my $d = do { local (@ARGV, $/) = $file; <> } // ''; select undef, undef, undef, 0.02; next if length $d != 108800 || $d eq $last; $last = $d;
    my %c; $c{$_}++ for unpack 'v*', $d; my $black = $c{0} // 0; my $bar = join('', map { substr $d, (160 + $_) * 640, 640 } 0) =~ /\xe3\xd0\xe3\xd0/;
    my $k = substr($d, 0, 90000) eq substr($load, 0, 90000) ? 'start-up' : keys %c < 3 ? 'blank' : $black > 45000 && $bar ? 'level-loading' : 'game';
    if ($k ne $kind) { print "$k\n"; $kind = $k; $n = 0 } $n++; print "moving\n" if $k eq 'game' && $n == 25;
}
P
su t-map12 -c "head -c 108800 /dev/zero > ~/panel; echo 'wait 60; closemenu; map map12; wait 60; +left; wait 100; quit' > ~/p.cfg; perl /tmp/panel.pl ~/panel /usr/share/brutalzero/loading.565 > /tmp/seen & SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null LV_LINUX_FBDEV_DEVICE=~/panel timeout 60 $R/bin/brutalzero +menu_main +exec ~/p.cfg > /tmp/panel.log 2>&1; rm ~/panel; sleep .3"
seen=$(grep -v blank /tmp/seen | tr '\n' ' '); grep -aq "video driver evdev" /tmp/panel.log || no "SDL took a display: $(grep -a 'video driver' /tmp/panel.log)"
case "$seen" in "start-up game "*"level-loading game "*moving*) ok "the panel shows: $seen";; *) no "the panel shows: $seen";; esac
su t-map11 -c "echo 'wait 60; printinv; quit' > ~/i.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map11 +exec ~/i.cfg" > /tmp/inv.log 2>&1
grep -q "BZ_Pistol #" /tmp/inv.log && ! grep -q "BdRifle #" /tmp/inv.log && ok "a new game starts with the pistol" || no "wrong first weapon: $(grep '#' /tmp/inv.log | tr -d '\n')"
echo 'god; give BZ_MP40; give BZ_GrenadeLauncher; give BZ_Railgun; give FlakCannon; give PlasmaAmmo 200; give FlakAmmo 10; wait 5; use BZ_MP40; wait 30; +attack; wait 40; -attack; wait 10; use BZ_GrenadeLauncher; wait 30; +attack; wait 20; -attack; wait 60; use BZ_Railgun; wait 30; +attack; wait 20; -attack; wait 40; use FlakCannon; wait 30; +attack; wait 10; -attack; wait 60; printinv; quit' > /tmp/guns.cfg
su t-map14 -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map14 +exec /tmp/guns.cfg" > /tmp/guns.log 2>&1
left() { sed -n "s/^ *$1 #[0-9]* (\([0-9]*\)\/.*/\1/p" /tmp/guns.log | tail -1; }    # from the inventory it prints
shots="MP40 $(left BZ_MP40Loaded) of 32, launcher $(left RocketAmmo) of 4, railgun $(left PlasmaAmmo) of 240, flak $(left FlakAmmo) of 15"
[ "$(left BZ_MP40Loaded)" -lt 32 ] && [ "$(left RocketAmmo)" -lt 4 ] && [ "$(left PlasmaAmmo)" -lt 240 ] && [ "$(left FlakAmmo)" -lt 15 ] && ok "the new weapons fire: $shots" || no "new weapons: $shots"
apt-get remove -y -qq brutalzero > /dev/null 2>&1; [ -e /usr/lib/brutalzero ] || [ -e $d ] && no "files left after removal" || ok "removes cleanly"
exit $bad
