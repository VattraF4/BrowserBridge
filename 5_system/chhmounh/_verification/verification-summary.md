# Verification summary — Chhmounh_V1, clean sandbox, 2026-12-13

Machine: fresh Linux sandbox, 2 cores. Toolchain installed from scratch:
rustc 1.100.1 (2026-11-25), cargo 1.100.1, node v24.23.0, python 3.12.16.
Nothing carried over from the build machine that produced `bin/`.

| Check | Command | Result |
|---|---|---|
| Rust tests | cargo test --workspace | 98 passed, 0 failed (17 suites) |
| Release build | cargo build --release --workspace | OK in 2m03s, 0 errors, ~22 warnings |
| Extension tests | node --test tests/*.test.js | 71 passed, 0 failed |
| Extension syntax | node --check on all extension JS | OK |
| chh selftest | bin/chh --selftest | ok (22 items) |
| chh-hub selftest | bin/chh-hub --selftest | ok |
| chhmounh-host selftest | bin/chhmounh-host --selftest | ok |
| psmux selftest | bin/psmux --selftest | ok |
| Benchmark, prebuilt binaries | benchmarks/bench2.py bin/chhmounh-host bin/chh-hub | bench2_prebuilt.json |
| Benchmark, fresh build | benchmarks/bench2.py target/release/... | bench2_fresh.json |
| Hub idle CPU | 6 s /proc/<pid>/stat sample | 0 ticks |
| Hub binding | ss -tln while running | 127.0.0.1:39101 only (loopback) |
| Hub RSS while running | /proc/<pid>/status | 1,888 kB |

Fresh-build binary sizes (stripped, rustc 1.100.1): chh 5.54 MB, chh-hub
2.37 MB, chhmounh-host 2.26 MB, psmux 0.62 MB, eye 0.40 MB.

Raw evidence in this folder: cargo-test.log, cargo-build.log,
bench2_prebuilt.json, bench2_fresh.json, comparison-report.md.

No source file was modified during verification; this zip's tree is
byte-identical to the uploaded Chhmounh_V1 sources (5_system/, Claude-Red/,
brain/, agents runtime data and other non-system folders are not included —
they are in the original Claude.zip).
