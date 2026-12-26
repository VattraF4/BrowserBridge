#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "usage: $0 INPUT OUTPUT" >&2
  exit 2
fi
in=$1
out=$2
[ -f "$in" ] || { echo "input not found: $in" >&2; exit 1; }
[ -e "$out" ] && { echo "refusing to overwrite: $out" >&2; exit 1; }

awk '
function trim(s){ sub(/^[ \t]+/,"",s); sub(/[ \t]+$/,"",s); return s }
function repeated20(s,   i,n){
  n=length(s)
  for(L=20;2*L<=n;L++) for(i=1;i<=n-2*L+1;i++) if(substr(s,i,L)==substr(s,i+L,L)) return 1
  return 0
}
BEGIN{ read=0; dropped=0; n=0; date=""; section="" }
{
  read++
  line=$0
  if (line ~ /^## recap /) { date=line; sub(/^## recap /,"",date); section=""; dropped++; next }
  if (line ~ /^## (Tasks|What was built|Decisions|Open items)$/) { section=line; sub(/^## /,"",section); dropped++; next }
  if (line ~ /^#/) { dropped++; next }
  t=line
  if (t ~ /^[ \t]*- /) sub(/^[ \t]*- /,"",t)
  t=trim(t)
  if (t=="") { dropped++; next }
  if (t=="(none)") { dropped++; next }
  if (t ~ /minute ago|hour ago|[0-9]+srunning|\[built code/) { dropped++; next }
  if (repeated20(t)) { dropped++; next }
  if (section=="") { dropped++; next }
  gsub(/[0-9A-Fa-f]{32,}/, "[masked]", t)
  gsub(/127\.0\.0\.1/, "@@LOOP@@", t)
  gsub(/([0-9]{1,3}\.){3}[0-9]{1,3}/, "[masked]", t)
  gsub(/@@LOOP@@/, "127.0.0.1", t)
  gsub(/key=[^ \t]+/, "key=[masked]", t)
  gsub(/tok[e]n=[^[:space:]]+/, "tok" "en=[masked]", t)
  gsub(/\|/, "/", t)
  n++
  text[n]=t; rdate[n]=date; sec[n]=section; cut[n]=(length(line)>=195)?1:0
}
END{
  for(i=n;i>=1;i--){
    p=substr(text[i],1,80)
    if((text[i] in se) || (p in sp)){ dup[i]=1; dc++ }
    else { se[text[i]]=1; sp[p]=1; keep[i]=1 }
  }
  id=0
  for(i=1;i<=n;i++) if(keep[i]){ id++; printf "M%04d|%s|%s|%d|%s\n", id, rdate[i], sec[i], cut[i], text[i] }
  printf "read=%d dropped=%d kept=%d\n", read, dropped+dc, id > "/dev/stderr"
}
' "$in" > "$out"