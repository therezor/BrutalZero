#!/bin/bash
# Runs inside a clean box that test.sh starts: "net" checks the network games, "light" the light package and its first start,
# nothing given checks all the rest, and "store" does that with the package for the store.
set -uo pipefail
bad=0; ok() { echo "ok    $*"; }; no() { echo "FAIL  $*"; bad=1; }
case ${1:-} in store|light) IN=$1/;; *) IN=;; esac; DEB=$(ls -t /deb/$IN*.deb 2>/dev/null | head -1); [ -f "$DEB" ] || { echo "FAIL  no package in build/, run ./build.sh first"; exit 1; }; echo "testing $DEB"
apt-get update -qq && apt-get install -y -qq --no-install-recommends "$DEB" > /tmp/apt.log 2>&1 && ok "installs with its dependencies" || { no "install"; tail /tmp/apt.log; exit 1; }
missing=$(ldd /usr/lib/brutalzero/lzdoom | grep "not found"); [ -z "$missing" ] && ok "all libraries found" || no "$missing"
R=/usr/share/APPLaunch d=$R/applications/brutalzero.desktop
said=$(dpkg-query -W -f '${Installed-Size}' brutalzero); is=$(dpkg -L brutalzero | while read -r f; do [ -f "$f" ] && stat -c %s "$f"; done | awk '{s += $1} END {print int(s / 1024)}')
[ $((said * 10)) -gt $((is * 9)) ] && [ $((said * 9)) -lt $((is * 10)) ] && ok "takes $((is / 1024)) MB, as it says" || no "takes $is KB, but says $said"
[ "$(ls $R/applications | wc -l)" = 1 ] && ok "one icon: $(sed -n 's/^Name=//p' $d)" || no "expected one icon, found: $(ls $R/applications)"
e=$(sed -n 's/^Exec=//p' $d); i=$(sed -n 's/^Icon=//p' $d)
case $e in /*) ;; *) no "Exec is not an absolute path";; esac
case $e in *[\|\&\;\<\>\$\`\\]*) no "Exec has a character the launcher refuses";; esac
[ -x "$e" ] || no "$e is not executable"; [ -f "$R/$i" ] || no "no icon at $R/$i"
[ "$(stat -c %s /usr/share/brutalzero/loading.565)" = 108800 ] && ok "loading picture is one screen" || no "loading picture has the wrong size"

F=/tmp/f/usr/share/brutalzero; [ -z "$IN" ] || dpkg -x "$(ls -t /deb/*.deb | head -1)" /tmp/f
mixed() {  # mixed <user> <user>: the first hosts a game with the full package, the second joins with the one that is installed
    local G="BZSYNC=/tmp/mixed SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60" guest t; rm -f /tmp/mixed?
    su "$2" -c "echo 'wait 45; bz_join 127.0.0.1; wait 5; +attack; +left; wait 120; bz_leave; wait 5; quit' > ~/n.cfg; ${G/mixed/mixed2} $R/bin/brutalzero +exec ~/n.cfg" > /tmp/mixed2.log 2>&1 & guest=$!
    su "$1" -c "mkdir -p ~/full; cp $F/brutalzero.ini ~/full/c.ini; echo 'wait 30; bz_netlevel 1; bz_host coop 2; wait 5; +forward; +attack; wait 140; bz_leave; wait 5; quit' > ~/h.cfg; ${G/mixed/mixed1} /tmp/f/usr/lib/brutalzero/lzdoom -iwad $F/freedoom2.wad -config ~/full/c.ini -savedir ~/full -noautoload -nostartup -width 320 -height 170 -file $F/maps.wad $F/bdlite.pk3 $F/guns.pk3 $F/story.pk3 $F/brutalzero.pk3 +sv_nofreelook 1 +exec ~/h.cfg" > /tmp/mixed1.log 2>&1; wait $guest
    t=$(perl -e 'my @l = map { open my $f, "/tmp/mixed$_" or die "player $_ has no log\n"; [<$f>] } 1, 2; my $n = (@{$l[0]} < @{$l[1]} ? @{$l[0]} : @{$l[1]}) - 1; for my $i (0 .. $n - 1) { my ($x, $y) = map { my @f = split " ", $_->[$i]; join " ", $f[0], @f[6 .. 11], @f[14 .. $#f] } @l; if ($x ne $y) { print "tic $i"; exit 1 } } print $n; exit($n < 60)' 2>&1) && ok "a full package and this one play together, the same game for $t tics" || no "a full package and this one: $t $(grep -ahiE 'version|same|gone' /tmp/mixed?.log | head -3)"
}
if [ "${1:-}" = light ]; then
L=/usr/lib/brutalzero S=/usr/share/brutalzero
# Only what may be passed on: nothing of BDLite, Project Brutality and Extermination Day, by name and by what is in the files
cat > /tmp/foreign.py <<'P'
import hashlib, os, subprocess, sys, zipfile
def parts(p):
    z = zipfile.ZipFile(p); return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
full, store = sys.argv[1:3]; theirs = {}
for p in ("bdlite", "guns", "story"): theirs.update({hashlib.sha1(d).digest(): f"{p}: {n}" for n, d in parts(f"{full}/usr/share/brutalzero/{p}.pk3").items() if len(d) > 60})
d = open(f"{full}/usr/share/brutalzero/maps.wad", "rb").read(); bad = []
for top, _, files in os.walk(store):
    for f in files:
        p = os.path.join(top, f); body = open(p, "rb").read()
        for n, x in (parts(p) if f.endswith(".pk3") else {f: body}).items():
            if (t := theirs.get(hashlib.sha1(x).digest())): bad.append(f"{f}/{n} = {t}")
        if f in ("bdlite.pk3", "guns.pk3", "story.pk3", "maps.wad") or body == d: bad.append(f)
print(*bad[:5]); sys.exit(bool(bad))
P
dpkg -x "$DEB" /tmp/s
what=$(python3 -I /tmp/foreign.py /tmp/f /tmp/s) && ok "nothing in it that may not be passed on" || no "foreign files: $what"
# first <user> <seconds until Enter> <then Esc after> [arguments]: open the game with a file for the panel and a pipe for the keys
cat > /tmp/press.py <<'P'
import os, struct, sys, time
fd = os.open(sys.argv[1], os.O_RDWR)
for a in sys.argv[2:]: wait, code = a.split(":"); time.sleep(float(wait)); os.write(fd, struct.pack("llHHi", 0, 0, 1, int(code), 1))
time.sleep(900)
P
first() { local u=$1 k=$2; shift 2; rm -f "/tmp/$u.keys"; mkfifo "/tmp/$u.keys"; [ -f "/tmp/$u.panel" ] || head -c 108800 /dev/zero > "/tmp/$u.panel"; chmod 666 "/tmp/$u".*
    python3 -I /tmp/press.py "/tmp/$u.keys" $k & local p=$!
    su "$u" -c "echo 'wait 60; quit' > ~/q.cfg; LV_LINUX_FBDEV_DEVICE=/tmp/$u.panel LV_LINUX_KEYBOARD_DEVICE=/tmp/$u.keys SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 400 $R/bin/brutalzero $* +exec ~/q.cfg" > "/tmp/$u.out" 2>&1; local r=$?; kill $p; return $r; }
useradd -m s1; useradd -m s2; useradd -m s3; H=.local/share/brutalzero/data
first s1 "4:1" +map map01; r=$?; [ $r = 0 ] && ! grep -aq "Hydroelectric" /tmp/s1.out && [ ! -e /home/s1/$H/recipe ] && ok "Esc on the first page closes it, and nothing was fetched" || no "Esc on the first page: exit $r"
t=$(date +%s); https_proxy=http://127.0.0.1:9 first s3 "4:28 8:1" +map map01; r=$?; t=$(($(date +%s) - t))
[ $r = 0 ] && [ $t -lt 30 ] && ! grep -aq "Hydroelectric" /tmp/s3.out && [ ! -e /home/s3/$H/recipe ] && ok "without a network it says so, and Esc closes it" || no "without a network: exit $r after $t s"
( mkdir /home/s2/Downloads; echo "not a pack" > /home/s2/Downloads/eday_old.zip; ln -s /deb/downloads/eday17.zip /home/s2/Downloads/EDAY_VANILLA.17.zip; chown -hR s2 /home/s2/Downloads; first s2 "9:28" +map map12 ) &
first s1 "4:28 12:1" +map map01; had=$(cat /home/s1/$H/recipe 2>/dev/null | wc -l); first s1 "4:28" +map map01
grep -aq "map01 - Hydroelectric Plant" /tmp/s1.out && [ -f /home/s1/$H/bdlite.pk3 ] && [ ! -e /home/s1/$H/work ] && ok "first start: stopped with $had parts done, went on, and plays Freedoom" || { no "first start"; tail -n 3 /tmp/s1.out /home/s1/$H/setup.log; }
wait %1 2>/dev/null; wait $(jobs -p | head -1) 2>/dev/null
for i in $(seq 120); do grep -aq "map12 - Return to Earth" /tmp/s2.out 2>/dev/null && break; sleep 2; done
grep -aq "map12 - Return to Earth" /tmp/s2.out && ok "first start with Extermination Day in Downloads plays its first level" || { no "first start with Extermination Day"; tail -n 3 /tmp/s2.out /home/s2/$H/setup.log; }
mkdir /home/s1/Downloads; echo "not a pack" > /home/s1/Downloads/eday_old.zip; rm /tmp/s1.out; first s1 "4:28" +map map02; a=$(grep -ac "map02 - " /tmp/s1.out); rm /tmp/s1.out; first s1 "60:28" +map map02
[ "$a" = 1 ] && grep -aq "map02 - " /tmp/s1.out && [ "$(wc -l < /home/s1/$H/other_zips)" = 1 ] && ok "another version of Extermination Day is pointed out once" || no "another version of Extermination Day: $a, $(cat /home/s1/$H/other_zips)"
# Both packages have to work out the same game, or they could not play with each other: same parts, same names, same lengths
cat > /tmp/alike.py <<'P'
import sys, zipfile
names = lambda p: [(i.filename, i.file_size) for i in zipfile.ZipFile(p).infolist()]
bad = [f for f in ("bdlite", "guns", "story") if names(f"{sys.argv[1]}/{f}.pk3") != names(f"{sys.argv[2]}/{f}.pk3") and [x for x in zip(names(f"{sys.argv[1]}/{f}.pk3"), names(f"{sys.argv[2]}/{f}.pk3")) if x[0] != x[1] and "TITLEPIC" not in x[0][0] and "M_DOOM" not in x[0][0]]]
if open(f"{sys.argv[1]}/maps.wad", "rb").read() != open(f"{sys.argv[2]}/maps.wad", "rb").read(): bad.append("maps")
print(*bad); sys.exit(bool(bad))
P
what=$(python3 -I /tmp/alike.py /tmp/f/usr/share/brutalzero /home/s2/$H) && ok "what the device makes is what the full package has" || no "made differently: $what"
mixed s1 s2
n=0; good=0; for m in $(seq -w 1 32); do ( mkdir -p /tmp/m$m; chown s1 /tmp/m$m; su s1 -c "cp -r ~/.local/share/brutalzero/. /tmp/m$m/; mkdir /tmp/m$m/brutalzero; mv /tmp/m$m/data /tmp/m$m/brutalzero/; echo 'wait 60; quit' > /tmp/m$m/q.cfg; XDG_DATA_HOME=/tmp/m$m SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 80 $R/bin/brutalzero +map map$m +exec /tmp/m$m/q.cfg" > /tmp/m$m.log 2>&1; rm -rf /tmp/m$m ) & n=$((n + 1)); [ $((n % 5)) = 0 ] && wait $(jobs -p | tail -5); done; wait $(jobs -p) 2>/dev/null
for m in $(seq -w 1 32); do if grep -aqi "^map$m - " /tmp/m$m.log && ! grep -aqiE "script error|unknown|fatal|could not|segmentation" /tmp/m$m.log; then good=$((good + 1)); else tail -2 /tmp/m$m.log; fi; done
[ $good = 32 ] && ok "all 32 levels of Freedoom start" || no "$good of 32 levels of Freedoom start"
exit $bad
fi
if [ "${1:-}" = net ]; then
# Network games. Every board works out the whole game by itself from everybody's keys, so all must log the same in every tic.
for i in 1 2 3 4; do useradd -m "t-net$i"; done
net() {  # net <players> <host's command> <what each does; {n} is its number, {last} a wait that lets the host leave last>
    local i go does; for i in $(seq 1 "$1"); do
        go="bz_join 127.0.0.1"; [ "$i" = 1 ] && go=$2
        does=${3//\{n\}/$i}; echo "wait $((20 + i * 10)); $go; wait 5; ${does//\{last\}/$((($1 - i) * 15 + 1))}" > "/home/t-net$i/n.cfg"; rm -f "/tmp/net$i.sync"
        su "t-net$i" -c "BZSYNC=/tmp/net$i.sync SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +exec ~/n.cfg" > "/tmp/net$i.log" 2>&1 &
    done; wait; }
cat > /tmp/same.pl <<'P'
# same.pl <players>: the first tic in which their logs differ. Fields 2 to 6 are each board's own player; who leaves first misses the last line.
my @l = map { open my $f, "/tmp/net$_.sync" or die "player $_ has no log\n"; [<$f>] } 1 .. shift; my $least = 1e9;
for my $o (@l[1 .. $#l]) { my $n = (@$o < @{$l[0]} ? @$o : @{$l[0]}) - 1; $least = $n if $n < $least;
    for my $i (0 .. $n - 1) { my ($x, $y) = map { my @f = split ' ', $_->[$i]; join ' ', $f[0], @f[6 .. 11], @f[14 .. $#f] } $l[0], $o; if ($x ne $y) { print "tic $i\n"; exit 1 } } }
print "$least\n"; exit($least < 60);
P
net 3 "sv_cheats 1; bz_netlevel 20; bz_host coop 3" "wait 30; give all; +forward; +attack; slot {n}; wait 11; slot 3; wait 9; netevent lastgun; wait 12; +left; slot 4; wait 1{n}; -left; weapnext; wait 40; +use; wait 5; -use; wait 40; +attack; wait 30; wait {last}; bz_leave; wait 5; quit"
t=$(perl /tmp/same.pl 3) && ok "three players have the same game for $t tics" || no "three players drift apart: $t $(grep -aiE 'gone|lost|version' /tmp/net?.log | head -3)"
for i in 1 2 3; do echo "+forward; wait $((i == 2 ? 60 : 230 - i * 10)); bz_leave; wait 5; quit" > /tmp/leave$i.cfg; done
net 3 "bz_netlevel 1; bz_host coop 3" "exec /tmp/leave{n}.cfg"; mv /tmp/net3.sync /tmp/net2.sync
t=$(perl /tmp/same.pl 2) && [ "$t" -gt 150 ] && grep -aq "Player 2 left" /tmp/net3.log && ok "when one leaves, the other two go on together" || no "after one left: $t"
net 4 "bz_dmlevel 2; bz_dmfrags 5; bz_host dm 4" "wait 90; wait {last}; bz_leave; wait 10; quit"
t=$(perl /tmp/same.pl 4) && hurt=$(awk 'NR == 5 { for (i = 15; i <= NF; i++) { split($i, a, ","); if (a[6] < 100) print a[1] } }' /tmp/net1.sync) && [ -z "$hurt" ] && ok "a deathmatch of four: each has a place of their own, the same game for $t tics" || no "deathmatch of four: $t, hurt at the start: $hurt"
kept=$(grep -hE "^(deathmatch|fraglimit|dmflags|dmflags2)=" /home/t-net2/.local/share/brutalzero/brutalzero.ini | grep -v "=0$"); [ -z "$kept" ] && ok "your own settings are back after a network game" || no "the host's rules stayed: $kept"
exit $bad
fi

if [ "${1:-}" = store ]; then
# The full package's game, file by file, but for the name in the menu and the music of other games
apt-get install -y -qq --no-install-recommends python3 > /dev/null 2>&1
cat > /tmp/differ.py <<'P'
import sys, zipfile
full, here = sys.argv[1:3]; bad = [f for f in ("maps.wad", "bdlite.pk3", "guns.pk3", "brutalzero.pk3", "freedoom2.wad") if open(f"{full}/{f}", "rb").read() != open(f"{here}/{f}", "rb").read()]
a, b = (zipfile.ZipFile(f"{d}/story.pk3") for d in (full, here)); tunes = [f"music/{t}.ogg" for t in "edmu04 edmu05 edmu06 edmu10 edmu11 edmu14 edmu17 edmu18 edmu19 duty".split()]
if a.namelist() != b.namelist(): bad.append("the names in story.pk3")
bad += sorted({n for n in a.namelist() if a.read(n) != b.read(n)} ^ {*tunes, "graphics/M_DOOM.png"})
bad += [n for n in tunes if b.read(n)[:4] != b"MThd" or len(a.read(n)) != len(b.read(n))]
print(*bad[:5]); sys.exit(bool(bad))
P
what=$(python3 -I /tmp/differ.py $F /usr/share/brutalzero) && ok "the full package's game, with Freedoom's music in place of other games'" || no "not as it should be: $what"
useradd -m t-mixed1; useradd -m t-mixed2; mixed t-mixed1 t-mixed2
fi
MAPS=$(cd /usr/lib/brutalzero/nodes && ls | sed 's/\.gzc//' | tr A-Z a-z)
echo 'wait 150; quit' > /tmp/play.cfg
play() {  # play <map>: start the game on it as a normal user, run 4 s, quit
    useradd -m "t-$1"
    su "t-$1" -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null BZLOADLOG=1 BZLOG=/tmp/$1.frames timeout 80 $R/bin/brutalzero +map $1 +exec /tmp/play.cfg" > "/tmp/$1.log" 2>&1
    echo "$?" > "/tmp/$1.code"
}
n=0; for m in $MAPS; do play "$m" & n=$((n + 1)); [ $((n % 5)) = 0 ] && wait; done; wait
[ $n = 16 ] || no "$n levels, expected 16"
for m in $MAPS; do
    f=$(wc -l < "/tmp/$m.frames" 2>/dev/null || echo 0); l=/tmp/$m.log
    grep -aiE "script error|unknown (type|texture|patch)|music .* not found|damaged|could not|couldn't|fatal|segmentation|invalid" "$l" | grep -av fluid | sort | uniq -c | head -5
    built=$(sed -n 's/^BZ *nodes built *\([0-9]*\) ms.*/\1/p' "$l"); ms=$(sed -n 's/^BZ level .* in \([0-9]*\) ms/\1/p' "$l")
    if grep -aqi "^$m - " "$l" && [ "$f" -ge 120 ]; then ok "$(grep -ai "^$m - " "$l" | head -1 | tr -d '\r'): loaded in ${ms:-?} ms (search tree ${built:-?} ms), $f frames, exit $(cat "/tmp/$m.code")"
    else no "$m: $f frames"; tail -5 "$l"; fi
done
[ -f /home/t-map12/.local/share/brutalzero/brutalzero.ini ] || no "no settings written"
su t-map12 -c "echo 'wait 40; quit' > ~/q.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +menu_main +exec ~/q.cfg" > /tmp/menu.log 2>&1; grep -aqi "unknown command" /tmp/menu.log && no "menu does not open at start" || ok "opens on the menu"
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
su t-map12 -c "echo 'wait 60; printinv; quit' > ~/i.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map12 +exec ~/i.cfg" > /tmp/inv.log 2>&1
others=$(grep -oE "^ *(BZ_[A-Za-z0-9]+|Bd[A-Za-z0-9]*(gun|Gun|Rifle|BFG|Launcher|Chainsaw)) #" /tmp/inv.log | grep -vE "BZ_Pistol(Loaded)? #" | tr -d '\n')
grep -q "BZ_Pistol #" /tmp/inv.log && [ -z "$others" ] && ok "a new game starts with the pistol and no other gun" || no "wrong first weapon: $others $(grep '#' /tmp/inv.log | tr -d '\n')"

# Every gun of the table: draw it, hold the trigger for two seconds, and see that ammunition went.
useradd -m t-guns; ALL=$(sed -n 's/^ dict(id="\([A-Za-z0-9]*\)".*/\1/p' /tools/gun_table.py)
fire() {
    local h=/home/t-guns/$1; mkdir -p "$h"
    echo "god; notarget; give BZ_$1; give RifleAmmo 100; give Shell 30; give RocketAmmo 20; give PlasmaAmmo 200; wait 3; use BZ_$1; wait 40; printinv; echo AFTER; +attack; wait 70; -attack; wait 5; printinv; quit" > "$h/fire.cfg"; chown -R t-guns "$h"
    su t-guns -c "HOME=$h SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map12 +exec $h/fire.cfg" > "/tmp/gun.$1.log" 2>&1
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
su t-keys -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map12 +exec ~/k.cfg" > /tmp/keys.log 2>&1
has() { sed -n "s/^ *$1 #[0-9]* (\([0-9]*\)\/.*/\1/p" /tmp/keys.log | tail -1; }
[ "$(has BZ_RifleLoaded)" -lt 30 ] && [ "$(has BZ_ShotgunLoaded)" = 8 ] && ok "last gun: back from the shotgun to the rifle" || no "last gun: rifle $(has BZ_RifleLoaded) of 30, shotgun $(has BZ_ShotgunLoaded) of 8"
[ "$(has GrenadeAmmo)" = 2 ] && ok "a grenade is thrown" || no "grenades: $(has GrenadeAmmo) of 3"
grep -aqi "unknown command" /tmp/keys.log && no "a key does nothing: $(grep -ai 'unknown command' /tmp/keys.log | sort -u | tr '\n' ' ')" || ok "all keys do something"
turns=$(perl -ne 'push @a, $1 if /angle: ([\d.]+)/; END { printf "%.1f %.0f", map { my $d = $a[$_] - $a[$_ + 1]; $d < 0 ? $d + 360 : $d } 0, 1 }' /tmp/keys.log)
perl -e 'exit !($ARGV[0] > 1 && $ARGV[0] < 3.5 && $ARGV[1] > 75 && $ARGV[1] < 125)' $turns && ok "turning: a tap ${turns% *} degrees, held 20 tics ${turns#* }" || no "turning: tap and hold $turns degrees"
# Settings of 0.2.2 and 0.3.0, with one key changed by their owner; and on the second start, one changed since
older() {  # older <name> <lines of the key section>...
    local u=t-$1 o=/home/t-$1/.local/share/brutalzero; shift; useradd -m $u; mkdir -p $o; [ $u = t-old3 ] && : > $o/.keys2
    printf '%s\n' "[GlobalSettings]" "snd_musicvolume=0.1" "" "[Doom.ConsoleVariables]" "am_backcolor=6c 54 40" "am_wallcolor=12 34 56" "" "[Doom.Bindings]" F=+forward R=+reload K=crouch "$@" "" "[Doom.AutomapBindings]" F=am_togglefollow C=am_clearmarks "" > $o/brutalzero.ini; chown -R $u /home/$u
    for i in 1 2; do su $u -c "echo 'wait 10; quit' > ~/q.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +menu_main +exec ~/q.cfg" > /tmp/$u.log 2>&1; [ $i = 1 ] && sed -i 's/^B=+zoom/B=+altattack/' $o/brutalzero.ini; done
    local lost=; for w in "M=+jump" "N=+altattack" "J=+reload" "H=weapprev" "K=crouch" "L=netevent lastgun" "B=+altattack" "9=menu_save" "R=+reload" "am_backcolor=00 00 00" "am_wallcolor=12 34 56"; do grep -qxF "$w" $o/brutalzero.ini || lost="$lost [$w]"; done
    grep -qE "^(S=menu_save|F=am_togglefollow|C=am_clearmarks)$" $o/brutalzero.ini && lost="$lost [an old key stayed]"
    grep -q "^snd_musicvolume=0\.1000" $o/brutalzero.ini || lost="$lost [music volume]"    # written back as 0.10000000149
    [ -z "$lost" ]
}
older old2 M=+jump S=menu_save L=menu_load && older old3 M=+altattack N=+reload B=+zoom "L=netevent lastgun" J=weapprev H=+jump 9=menu_save 0=menu_load && ok "older settings get the new keys once, and keep what their owner changed" || no "older settings: $(grep -hE '^[A-Z0-9]=' /home/t-old[23]/.local/share/brutalzero/brutalzero.ini | tr '\n' ' ')"
# Every sound our own code asks for, and every one the level pack brings, must lead to a file: one that does not is only silent.
su t-map12 -c "echo 'wait 5; soundlist; quit' > ~/s.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +map map12 +exec ~/s.cfg" > /tmp/sounds.log 2>&1
cat > /tmp/sounds.pl <<'P'
my %s; open L, '/tmp/sounds.log'; while (<L>) { s/\x1c.//g; $s{lc $1} = $2 if /^\s*\d+\. (\S+) (.*\S)/ }
my @w; for my $p (qw(story guns brutalzero)) { for (`unzip -p /usr/share/brutalzero/$p.pk3 'sndinfo*' 'SNDINFO*' 2>/dev/null`) { push @w, $1 if /^\s*(?:\$random\s+)?(\w[\w\/.-]*)\s/ } }
for (`unzip -p /usr/share/brutalzero/brutalzero.pk3 VEHICLES STORY`) { if (/PlaySound\(([^;]*)/) { my $x = $1; push @w, $1 while $x =~ /"([\w\/]+)"/g } push @w, $1 while /(?:Sound|Engine|Starting|Leaving) "([\w\/]+)"/g }
my %seen; @w = grep { !$seen{lc $_}++ } @w; my @bad = grep { !defined $s{lc $_} || $s{lc $_} =~ /not present/ } @w; print scalar(@w), " @bad\n"; exit(@bad || @w < 100);
P
apt-get install -y -qq --no-install-recommends unzip > /dev/null 2>&1; heard=$(perl /tmp/sounds.pl) && ok "$heard sounds, none missing" || no "sounds without a file: $heard"
# Nothing may stay undrawn. With the screen painted white before each picture, a hole is white: 0.4.3 had thousands of dots.
apt-get install -y -qq --no-install-recommends python3-minimal > /dev/null 2>&1
cat > /tmp/white.py <<'P'
import struct, sys, zlib
d = open(sys.argv[1], "rb").read(); at, data, pal = 8, b"", None
while at < len(d):
    n, k = struct.unpack_from(">I4s", d, at); body = d[at + 8:at + 8 + n]; at += n + 12
    if k == b"IHDR": w, h, _, kind = struct.unpack_from(">IIBB", body)
    if k == b"PLTE": pal = body
    if k == b"IDAT": data += body
data = zlib.decompress(data); s = 1 if kind == 3 else 3; row = bytearray(w * s); white = 0
for y in range(h):
    f, line = data[y * (w * s + 1)], bytearray(data[y * (w * s + 1) + 1:(y + 1) * (w * s + 1)])
    for i in range(w * s):
        a, b, c = line[i - s] if i >= s else 0, row[i], row[i - s] if i >= s else 0; p = a + b - c
        line[i] = line[i] + (0, a, b, (a + b) // 2, min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2])[f] & 255
    row = line; white += sum(min(pal[3 * v:3 * v + 3] if s == 1 else line[3 * i:3 * i + 3]) > 250 for i, v in enumerate(line if s == 1 else range(w)))
print(white)
P
useradd -m t-sky; su t-sky -c "{ printf 'notarget; god; wait 60; r_clearbuffer 2; '; n=0; for p in '-5841 -552' '-7393 -1618' '-11910 1799'; do n=\$((n + 1)); printf 'warp %s; wait 6; ' \"\$p\"; for a in 1 2 3 4 5 6 7 8; do printf '+left; wait 12; -left; wait 2; screenshot /home/t-sky/%s.%s.png; ' \$n \$a; done; echo; echo \"exec /home/t-sky/\$n.cfg\"; done; } > ~/all; awk '/^exec/ { print >> f; f = \"/home/t-sky/\" ++n \".cfg\"; next } { if (!f) f = \"/home/t-sky/0.cfg\"; printf \"%s\", \$0 >> f }' ~/all; echo 'wait 3; quit' >> ~/3.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +skill 1 +map map12 +exec ~/0.cfg" > /tmp/sky.log 2>&1
holes=0; shots=0; for f in /home/t-sky/*.png; do v=$(python3 -I /tmp/white.py "$f"); shots=$((shots + 1)); [ "${v:-9999}" -gt "$holes" ] && holes=${v:-9999}; done
[ "$shots" = 24 ] && [ "$holes" -lt 40 ] && ok "the far land and the sky are whole in $shots views" || no "undrawn dots in the far land or the sky: $holes in one of $shots views"
# The vehicles: get in, drive and shoot, get out; and the enemy's tank on the third level is there.
ride() { useradd -m "t-ride-$1"; echo "god; notarget; wait 60; warp $2; wait 8; +use; wait 2; -use; wait 30; printinv; echo RIDING; +forward; +attack; wait 40; -attack; -forward; +use; wait 2; -use; wait 30; printinv; wait 5; quit" > /home/t-ride-$1/$1.cfg
    su "t-ride-$1" -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +skill 1 +map $1 +exec ~/$1.cfg" > /tmp/ride.$1.log 2>&1
    perl -ne '$k = 1 if /^RIDING/; $n[$k // 0]++ if /^\s*BZ_Ride #/; END { exit !($n[0] && !$n[1]) }' /tmp/ride.$1.log; }
rides=(); for r in "map20 -13536 -4716" "map21 -150 -2110" "map12 -2850 -1080" "map16 -7780 4640"; do ride "${r%% *}" "${r#* }" & rides+=($!); done
all=1; for r in "${rides[@]}"; do wait "$r" || all=; done
[ -n "$all" ] && ok "tank, walker and motorcycles: in, off and out again" || no "a vehicle does not work: $(grep -a BZ_Ride /tmp/ride.*.log | tr '\n' ' ')"
# A motorcycle in the channel of the second level: 60 tics of gas take it 770 units far on a road, in water much less.
su t-ride-map12 -c "echo 'god; notarget; wait 60; warp -3900 100; wait 3; summon BZ_Bike; wait 8; +use; wait 2; -use; wait 60; currentpos; +forward; wait 60; currentpos; quit' > ~/wet.cfg; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +skill 1 +map map15 +exec ~/wet.cfg" > /tmp/wet.log 2>&1
far=$(perl -ne 'push @p, [$1, $2] if /position: \(([-\d.]+),([-\d.]+)/; END { print @p == 2 ? int sqrt(($p[0][0] - $p[1][0]) ** 2 + ($p[0][1] - $p[1][1]) ** 2) : 0 }' /tmp/wet.log)
[ "$far" -gt 300 ] && [ "$far" -lt 600 ] && ok "water slows the motorcycle: $far units" || no "motorcycle in water: $far units"
# On the first level the map itself has nobody near the start. Walk about for 25 s: some must have been met.
useradd -m t-walk
{ printf 'god; wait 10; '; for t in "left 11" "right 17" "left 26" "right 9" "left 22"; do set -- $t; printf '+forward; wait 40; +%s; wait %s; -%s; wait 35; +jump; wait 4; -jump; wait 30; +%s; wait 8; -%s; wait 40; -forward; echo LIST; currentpos; monster; ' $1 $2 $1 $1 $1; done; echo quit; } > /home/t-walk/w.cfg
su t-walk -c "SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ALSOFT_DRIVERS=null timeout 60 $R/bin/brutalzero +skill 1 +map map12 +exec ~/w.cfg" > /tmp/walk.log 2>&1
near=$(perl -ne 'if (/^LIST/) { $n = 0 } elsif (/position: \(([-\d.]+),([-\d.]+)/) { ($x, $y) = ($1, $2) } elsif (/^\w+ .*?\(([-\d.]+),\s*([-\d.]+)/) { $n++ if sqrt(($1 - $x) ** 2 + ($2 - $y) ** 2) < 900; $m = $n if $n > $m } END { print $m // 0 }' /tmp/walk.log)
[ "$near" -ge 2 ] && ok "the first level is not empty: $near soldiers near at once" || no "the first level is empty ($near near)"
apt-get remove -y -qq brutalzero > /dev/null 2>&1; [ -e /usr/lib/brutalzero ] || [ -e $d ] && no "files left after removal" || ok "removes cleanly"
exit $bad
