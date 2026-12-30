# new_keys.awk <settings that ship> <settings in use>: the settings in use, with the keys that ship.
# A key that still does what 0.2 gave it changes, a key that did nothing gets its new use, any other stays.
BEGIN {
    B = "[Doom.Bindings]"; A = "[Doom.AutomapBindings]"
    old[B, "M"] = "+jump"; old[B, "K"] = "screenshot"; old[B, "S"] = "menu_save"; old[B, "L"] = "menu_load"
    old[A, "0"] = "am_gobig"; old[A, "P"] = "am_toggletexture"; old[A, "F"] = "am_togglefollow"
    old[A, "G"] = "am_togglegrid"; old[A, "C"] = "am_clearmarks"; old[A, "M"] = "am_setmark"
}
function finish(  i, k) {                               # at the end of a section: the keys it did not have
    if (at == B || at == A) for (i = 1; i <= n[at]; i++) { k = order[at, i]; if (!((at, k) in seen)) print k "=" new[at, k] }
}
{ sub(/\r$/, "") }
NR != FNR && FNR == 1 { at = "" }
/^\[/ { if (NR != FNR) finish(); at = $0; if (NR != FNR) { had[at] = 1; print }; next }
NR == FNR { if ((at == B || at == A) && (i = index($0, "="))) { k = substr($0, 1, i - 1); new[at, k] = substr($0, i + 1); order[at, ++n[at]] = k }; next }
(at == B || at == A) && /^$/ { next }
(at == B || at == A) && (i = index($0, "=")) {
    k = substr($0, 1, i - 1); v = substr($0, i + 1)
    if (tolower(v) == old[at, k] && old[at, k] != "") next  # the new one, if any, follows at the end
    seen[at, k] = 1
}
$0 == "displaynametags=0" { $0 = "displaynametags=2" }
{ print }
END { finish(); for (s in n) if (!(s in had)) { at = s; print "\n" s; finish() } }
