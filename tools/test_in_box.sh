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
others=$(grep -oE "^ *(BZ_[A-Za-z0-9]+|Bd[A-Za-z0-9]*(gun|Gun|Rifle|BFG|Launcher|Chainsaw)) #" /tmp/inv.log | grep -vE "BZ_Pistol(Loaded)? #" | tr -d '\n')
grep -q "BZ_Pistol #" /tmp/inv.log && [ -z "$others" ] && ok "a new game starts with the pistol and no other gun" || no "wrong first weapon: $others $(grep '#' /tmp/inv.log | tr -d '\n')"

# Every gun of the table: draw it, hold the trigger for two seconds, and see that ammunition went.
useradd -m t-guns; ALL=$(sed -n 's/^ dict(id="\([A-Za-z0-9]*\)".*/\1/p' /tools/gun_table.py)
fire() {
    local h=/home/t-guns/$1; mkdir -p "$h"
    echo "god; notarget; give BZ_$1; give RifleAmmo 100; give Shell 30; give RocketAmmo 20; give PlasmaAmmo 200; wait 3; use BZ_$1; wait 40; printinv; echo AFTER; +attack; wait 70; -attack; wait 5; printinv; quit" > "$h/fire.cfg"; chown -R t-guns "$h"
    su t-guns -c "HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map14 +exec $h/fire.cfg" > "/tmp/gun.$1.log" 2>&1
}
n=0; for g in $ALL; do fire "$g" & n=$((n + 1)); [ $((n % 9)) = 0 ] && wait; done; wait
fired=0 dry=
for g in $ALL; do
    used=$(perl -ne '$k = 1 if /^AFTER/; $s[$k // 0] += $1 if /^\s*(?:RifleAmmo|Shell|RocketAmmo|PlasmaAmmo|BZ_\w+Loaded) #\d+ \((\d+)\//; $have = 1 if /^\s*BZ_'"$g"' #/; END { print $have ? $s[0] - $s[1] : "none" }' "/tmp/gun.$g.log")
    if [ "$used" != none ] && { [ "$g" = Chainsaw ] || [ "$used" -gt 0 ]; }; then fired=$((fired + 1)); else dry="$dry $g($used)"; fi
done
[ "$fired" = 26 ] && ok "all $fired guns draw and fire" || no "$fired guns fire, not:$dry"
# The keys: every one does something the game knows, and swapping guns, throwing a grenade and turning work.
useradd -m t-keys
sed -n '/^\[Doom.Bindings\]/,/^\[Doom.Automap/s/^[^=]*=\(.*\)/\1/p' /usr/share/brutalzero/brutalzero.ini | sort -u | grep -vE "^(pause|toggleconsole|menu_save|menu_load)$" | while read -r c; do case $c in +*) printf '%s; wait 2; -%s; wait 2; ' "$c" "${c#+}";; *) printf '%s; wait 2; ' "$c";; esac; done > /tmp/all.keys
echo "god; notarget; give BZ_Rifle; give BZ_Shotgun; wait 3; use BZ_Rifle; wait 40; use BZ_Shotgun; wait 40; netevent lastgun; wait 40; +attack; wait 12; -attack; wait 20; +zoom; wait 3; -zoom; wait 60; printinv; currentpos; +right; wait 3; -right; wait 3; currentpos; +right; wait 20; -right; wait 3; currentpos; $(cat /tmp/all.keys) wait 5; quit" > /home/t-keys/k.cfg
su t-keys -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map11 +exec ~/k.cfg" > /tmp/keys.log 2>&1
has() { sed -n "s/^ *$1 #[0-9]* (\([0-9]*\)\/.*/\1/p" /tmp/keys.log | tail -1; }
[ "$(has BZ_RifleLoaded)" -lt 30 ] && [ "$(has BZ_ShotgunLoaded)" = 8 ] && ok "last gun: back from the shotgun to the rifle" || no "last gun: rifle $(has BZ_RifleLoaded) of 30, shotgun $(has BZ_ShotgunLoaded) of 8"
[ "$(has GrenadeAmmo)" = 2 ] && ok "a grenade is thrown" || no "grenades: $(has GrenadeAmmo) of 3"
grep -aqi "unknown command" /tmp/keys.log && no "a key does nothing: $(grep -ai 'unknown command' /tmp/keys.log | sort -u | tr '\n' ' ')" || ok "all keys do something"
turns=$(perl -ne 'push @a, $1 if /angle: ([\d.]+)/; END { printf "%.1f %.0f", map { my $d = $a[$_] - $a[$_ + 1]; $d < 0 ? $d + 360 : $d } 0, 1 }' /tmp/keys.log)
perl -e 'exit !($ARGV[0] > 1 && $ARGV[0] < 3.5 && $ARGV[1] > 75 && $ARGV[1] < 125)' $turns && ok "turning: a tap ${turns% *} degrees, held 20 tics ${turns#* }" || no "turning: tap and hold $turns degrees"
# Settings of 0.2.2, with one key changed by their owner
useradd -m t-old; o=/home/t-old/.local/share/brutalzero; mkdir -p $o
printf '%s\n' "[GlobalSettings]" "snd_musicvolume=0.1" "" "[Doom.Bindings]" F=+forward M=+jump K=crouch S=menu_save L=menu_load R=+reload "" "[Doom.AutomapBindings]" F=am_togglefollow C=am_clearmarks "" > $o/brutalzero.ini; chown -R t-old /home/t-old
for i in 1 2; do su t-old -c "echo 'wait 10; quit' > ~/q.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +menu_main +exec ~/q.cfg" > /tmp/old.log 2>&1; [ $i = 1 ] && sed -i 's/^M=+altattack/M=+jump/' $o/brutalzero.ini; done
lost=
for w in "M=+jump" "K=crouch" "L=netevent lastgun" "B=+zoom" "9=menu_save" "R=+reload"; do grep -qxF "$w" $o/brutalzero.ini || lost="$lost [$w]"; done
grep -qE "^(S=menu_save|F=am_togglefollow|C=am_clearmarks)$" $o/brutalzero.ini && lost="$lost [an old key stayed]"
grep -q "^snd_musicvolume=0\.1000" $o/brutalzero.ini || lost="$lost [music volume]"    # written back as 0.10000000149
[ -z "$lost" ] && ok "older settings get the new keys once, and keep what their owner changed" || no "older settings: $lost"
apt-get remove -y -qq brutalzero > /dev/null 2>&1; [ -e /usr/lib/brutalzero ] || [ -e $d ] && no "files left after removal" || ok "removes cleanly"
exit $bad
