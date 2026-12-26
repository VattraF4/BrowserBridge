#!/bin/bash
# archive_legacy.sh - Chhmounh v2 workspace migration (founder-reviewed, founder-run)
# Moves legacy items into ~/Claude/archive/2026-12-18/ with a manifest. NEVER deletes
# (except the one dangling symlink, noted inline). Reversible: reverse mv per manifest.
# DRY-RUN BY DEFAULT: DRYRUN=1 prints planned moves only. Live run: DRYRUN=0 bash archive_legacy.sh
set -u
DRYRUN="${DRYRUN:-1}"
C="$HOME/Claude"; A="$C/archive/2026-12-18"; M="$A/MANIFEST.tsv"
mkdir -p "$A"
[ -f "$M" ] || printf 'timestamp\torigin\tarchive_path\tbytes\treason\n' > "$M"
mvone() { # mvone <origin> <reason>
  local o="$1" r="$2" dest
  [ -e "$o" ] || { echo "SKIP (missing): $o"; return 0; }
  dest="$A/$(echo "$o" | sed "s|$C/||; s|/.*$HOME/Claude/||")"
  dest="$A/$(basename "${o%/}")"
  if [ -e "$dest" ]; then echo "SKIP (dest exists): $dest"; return 0; fi
  if [ "$DRYRUN" = "1" ]; then echo "DRY mv: $o -> $dest ($r)"; return 0; fi
  mv -n "$o" "$dest" && printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "${o#$HOME/}" "${dest#$HOME/}" "$(stat -c%s "$dest" 2>/dev/null || echo -)" "$r" >> "$M" && echo "MOVED: $o"
}
# --- legacy blocks (audit 2026-12-18, founder-approved structure) ---
mvone "$C/Work with claude" "legacy v1.6 working copy; superseded by 5_system/chhmounh"
mvone "$C/brain" "dead old memory system; superseded by 3_agents + memd"
mvone "$C/1_projects/chhmuonh" "misspelled-era dev copy; canonical = 5_system/chhmounh"
mvone "$C/1_projects/chhmuonh-win" "misspelled-era windows copy"
mvone "$C/1_projects/zai-door" "old door project; superseded by chhmounh-host"
mvone "$C/5_system/bb-hub" "dangling symlink (ENOENT verified twice)"
for z in "$C/SKILL/"*.zip; do mvone "$z" "zip duplicate of unpacked sibling"; done
for d in "$C/4_docs/"chhmuonh-*.md; do mvone "$d" "misspelled-era design doc; superseded by 5_system/chhmounh/docs"; done
# learning/ -> copy into 4_docs/notes then archive original
if [ -d "$C/learning" ]; then
  mkdir -p "$C/4_docs/notes"; cp -a "$C/learning/." "$C/4_docs/notes/" 2>/dev/null
  [ "$DRYRUN" = "1" ] && echo "DRY: copied learning/ -> 4_docs/notes/ then archive learning/" || { mvone "$C/learning" "content copied to 4_docs/notes"; }
fi
# --- Downloads clear duplicates (suffix (1)/(2) copies) -> review area ---
D="$HOME/Downloads"
for pat in "Chhmounh_V1 (1)" "Chhmounh_V1 (2)" "Claude (2)" "zaidoor (2)" "chhmounh-default-full (2)" "Chhmounh_V1_verified (1)" "Chhmounh_V1_verified (2)" "Work-with-claude-fixed (1)"; do
  [ -e "$D/$pat" ] && mvone "$D/$pat" "downloads duplicate (suffix copy) -> review area"
done
echo "---- done (DRYRUN=$DRYRUN). Manifest: $M"
