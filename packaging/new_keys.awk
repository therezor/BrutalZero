# new_keys.awk <settings that ship> <settings in use>: the settings in use, with the keys that ship.
# So do the colours of the map, which were brown on brown.
# A key that still does what 0.2 or 0.3.0 gave it changes, a key that did nothing gets its new use, any other stays.
BEGIN {
    B = "[Doom.Bindings]"; A = "[Doom.AutomapBindings]"
    old[B, "M"] = "+jump"; old[B, "K"] = "screenshot"; old[B, "S"] = "menu_save"; old[B, "L"] = "menu_load"
    old3[B, "M"] = "+altattack"; old3[B, "N"] = "+reload"; old3[B, "J"] = "weapprev"; old3[B, "H"] = "+jump"
    old[A, "0"] = "am_gobig"; old[A, "P"] = "am_toggletexture"; old[A, "F"] = "am_togglefollow"
    V = "[Doom.ConsoleVariables]"; split("am_backcolor 6c.54.40 am_wallcolor 2c.18.08 am_secretwallcolor 00.00.00 am_fdwallcolor 88.70.58 am_cdwallcolor 4c.38.20 am_yourcolor fc.e8.d8 am_intralevelcolor 00.00.ff", c, " ")
    for (i = 1; i in c; i += 2) { gsub(/\./, " ", c[i + 1]); drab[c[i]] = c[i + 1] }
    old[A, "G"] = "am_togglegrid"; old[A, "C"] = "am_clearmarks"; old[A, "M"] = "am_setmark"
}
function finish(  i, k) {                               # at the end of a section: the keys it did not have
    if (at == B || at == A) for (i = 1; i <= n[at]; i++) { k = order[at, i]; if (!((at, k) in seen)) print k "=" new[at, k] }
}
{ sub(/\r$/, "") }
NR != FNR && FNR == 1 { at = "" }
/^\[/ { if (NR != FNR) finish(); at = $0; if (NR != FNR) { had[at] = 1; print }; next }
NR == FNR { if (at == V && (i = index($0, "="))) fresh[substr($0, 1, i - 1)] = $0
    if ((at == B || at == A) && (i = index($0, "="))) { k = substr($0, 1, i - 1); new[at, k] = substr($0, i + 1); order[at, ++n[at]] = k }; next }
(at == B || at == A) && /^$/ { next }
(at == B || at == A) && (i = index($0, "=")) {
    k = substr($0, 1, i - 1); v = substr($0, i + 1)
    if (v != "" && (tolower(v) == old[at, k] || tolower(v) == old3[at, k]) && v != new[at, k]) next    # the new one, if any, follows at the end
    seen[at, k] = 1
}
at == V && (i = index($0, "=")) && (k = substr($0, 1, i - 1)) in drab && tolower(substr($0, i + 1)) == drab[k] && k in fresh { $0 = fresh[k] }
$0 == "displaynametags=0" { $0 = "displaynametags=2" }
{ print }
END { finish(); for (s in n) if (!(s in had)) { at = s; print "\n" s; finish() } }
