#!/bin/bash
# triage.sh BIN : one-shot overview (type, packing, imports, strings, crypto constants)
f="$1"
echo "== file"; file -b "$f" | cut -c1-200; sha256sum "$f" | cut -c1-16
echo "== size"; sz=$(stat -c %s "$f"); gz=$(gzip -9 -c "$f" | wc -c); echo "size=$sz gzip=$gz ratio=$(( gz * 100 / sz ))pct (over 95 means packed or encrypted)"
echo "== packer"; LC_ALL=C grep -aq "UPX!" "$f" && echo "UPX marker found" || echo "no UPX marker"
echo "== elf"; readelf -h "$f" 2>/dev/null | grep -E "Class|Machine|Type|Entry" | sed "s/  */ /g"
echo "== libs"; readelf -d "$f" 2>/dev/null | grep NEEDED | sed "s/.*\[//;s/\]//" | tr "\n" " "; echo
echo "== imports"; readelf --dyn-syms -W "$f" 2>/dev/null | grep " UND " | awk "{print \$8}" | sed "s/@.*//" | tr "\n" " " | cut -c1-600; echo
echo "== strings"; strings -n 6 "$f" | grep -i -E "flag|ctf|pass|key|secret|correct|wrong|success|fail|http|license" | head -20
echo "== crypto"; for p in "SHA256=\x98\x2f\x8a\x42" "MD5=\x78\xa4\x6a\xd7" "AES_SBOX=\x63\x7c\x77\x7b\xf2\x6b\x6f\xc5" "TEA=\xb9\x79\x37\x9e" "CRC32=\x96\x30\x07\x77" "CHACHA=expand 32-byte k"; do n=${p%%=*}; h=${p#*=}; LC_ALL=C grep -aqP "$h" "$f" && echo "found $n"; done
if file -b "$f" | grep -q "PE32"; then echo "== pe imports (DLLs)"; objdump -p "$f" 2>/dev/null | grep "DLL Name:" | sed "s/.*DLL Name: //" | tr "\n" " "; echo; echo "== pe sections"; objdump -h "$f" | awk "/^ +[0-9]+ /{print \$2, \$3}" | tr "\n" ";"; echo; fi
echo "== end"
