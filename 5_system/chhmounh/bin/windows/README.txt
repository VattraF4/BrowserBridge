Prebuilt Windows x64 binaries (PE32+), built from 5_system/chhmounh sources
(cargo build --release --target x86_64-pc-windows-gnu --workspace).

chh.exe             the CLI (chat, memory, fs, traffic, update, doctor)
chh-hub.exe         the loopback WebSocket hub
chhmounh-host.exe   the native-messaging host (browser bridge)
psmux.exe           the portable multiplexer
eye.exe             screen-eye helper (xdg-portal; Linux use only)
fake-tmux.exe       deterministic tmux stub for tests/benchmarks

scripts/install.ps1 copies these to %LOCALAPPDATA%\chhmounh\bin.
Linux binaries (no extension) sit one level up in this same folder.
