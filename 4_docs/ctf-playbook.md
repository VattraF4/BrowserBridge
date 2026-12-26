# CTF Playbook (first-hour checklists per category)
Run cheap broad checks before any theory. An item here is a check, not a hypothesis: it tells you what to look at, never what to conclude. Grep this file for the matching '## ' heading, read only that section.

## rev
- file, strings -n 8 (and -e l for UTF-16), binwalk, checksec --file=BIN.
- Static: entry point, imports/exports, suspicious syscalls (ptrace, fork, alarm = anti-debug), string xrefs to "flag"/"correct"/"wrong", any embedded flag-format regex hit.
- Compare func count and sizes against symbol table; stripped binary -> diff against an unstripped build of the same toolchain if one exists.
- Packed/obfuscated: entropy by section (high entropy = packed or encrypted), compare file size vs mapped size, look for a self-modifying loop (write to .text) before trusting static reads.
- Dynamic: run under strace -f and ltrace once each, no theory needed yet, just see what it touches (files, env, network, time).
- Anti-debug present -> patch the check or use a stealth approach before going further; note which check and why it fires.
- Language fingerprints: Go (large binary, runtime.* symbols), Rust (core::panicking, no libc strings), .NET/Java -> decompile instead of disassemble (ilspy/dotPeek, jadx/cfr).
- VM/bytecode challenge: dump the opcode table first (every opcode value and its handler address) before reading any handler logic.

## pwn
- file, checksec (RELRO, canary, NX, PIE, stripped), file offsets of .text/.data/.bss via readelf -S.
- libc: ldd or the provided libc.so, confirm version/build id, locate one_gadget offsets early even if unused yet.
- Crash triage: run with a cyclic pattern, get the exact offset to return address/saved rbp before picking an exploit class.
- Check for: format string (printf with user buffer as fmt), off-by-one in a size check, missing bounds check on an index, UAF (free then reuse without null), integer under/overflow feeding a malloc/memcpy size.
- Protections present -> name the bypass needed (canary leak, PIE leak, ASLR brute if static) before writing the exploit.
- Remote vs local libc mismatch is the most common wasted hour: pin the exact libc file the remote uses before computing any offset.

## crypto
- Identify the primitive first: block size, mode (ECB pattern repeats, CBC bit-flip, CTR/stream reuse), key/nonce reuse across messages, modulus size and factors (small factors, close primes -> Fermat, shared factor across two moduli -> GCD).
- RSA checklist: e small (3) with no padding -> cube-root attack; e and phi share factor; n factorable (factordb, yafu); two ciphertexts same n different e (common modulus); Wiener/Boneh-Durfee only if d looks small; partial key/leaked bits.
- Hash/MAC: length-extension possible (MD5/SHA1/SHA256 with a secret-prefix MAC and no HMAC), compare the construction to the textbook attack before building one.
- Classical/encoding layers: check for stacked encodings (base64 of base32 of hex of rot13) before assuming a "real" cipher; run a multi-decoder sweep once, not repeatedly by hand.
- Always build or state the oracle: what distinguishes a correct key/plaintext from a wrong one, and prove it on a known sample before searching.
- PRNG: identify the generator (Mersenne Twister, LCG) from output spacing before trying to predict it; note if seed is time-based (bound the search by file/submission timestamps).

## web
- View source, robots.txt, sitemap.xml, /.git, /.env, /.well-known, response headers (server, cookies, CSP, any custom header), and any JS bundle for hidden routes or hardcoded secrets.
- Map every input: URL params, form fields, cookies, headers, file upload fields, JSON body keys. Note which are reflected, which hit a DB, which hit a filesystem path, which hit a template.
- Try one canonical probe per class, not a scanner sweep: SQLi (' and a boolean pair), XSS (reflected marker string), path traversal (../ in a file param), SSTI (a math expression in a templated field), auth bypass (role/id in a cookie or JWT, check alg=none and weak secret).
- Check client-side logic (JS) for the real validation boundary; the server often trusts what the client was supposed to check.
- Note the framework/version from error pages or headers; check known CVEs for that exact version before generic fuzzing.

## forensics
- file, exiftool, binwalk -e, strings on the whole blob and on each embedded file.
- Images: check dimensions vs expected, trailing data after the format's end marker (IEND, EOI), LSB sweep (zsteg/stegsolve-style channel/bit view) only after plain metadata and trailing-data checks are clear.
- Archives/containers: list contents, check for an encrypted entry, a wrong CRC, a duplicate filename, or a zip inside a zip.
- pcap: protocol hierarchy and conversations first, then follow streams for the ones carrying non-standard ports or odd volume, export objects (http/smb) before manual byte-picking.
- Disk/memory images: identify the filesystem/OS, mount or use the matching parser (volatility profile match for a memory dump) before searching for files by hand.
- Timestamps across artifacts (file mtime, EXIF date, log lines) are often the author's intended correlation clue: line them up before discarding them.

## misc
- Identify the format before the puzzle: is this a known file type with a twist, a custom binary format (read the first 64 bytes as a hexdump and look for a magic/version/length field), or pure logic/puzzle with no binary at all.
- Encoding sweep (base64/32/16/85, hex, URL, HTML entities, rot-N) run once as a chain-detector, not repeated manually per guess.
- If the challenge ships source for a checker/generator, read it fully before touching the data it produced; the generator usually is the oracle.
- Treat flavor text and the challenge title as hints, not decoration; re-read them after the artifact map if stuck.
