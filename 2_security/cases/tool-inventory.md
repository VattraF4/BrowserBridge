# Tool inventory (agent3, 2026-11-18, read-only check, host x86_64)

## Verified present
- wine 10.0 at /usr/bin/wine (packages wine, wine64, wine32:i386, winetricks installed; i386 foreign arch enabled; wine64 not in PATH)
- frida 17.27.0 and frida-tools 14.13.2, only inside ~/ctf-env/bin (not in system PATH)
- objdump and readelf (host x86_64 binutils), binfmt-support 2.2.2
- Ghidra AARCH64 processor module at /opt/ghidra/Ghidra/Processors/AARCH64 (includes AARCH64_AppleSilicon.sla)

## Verified MISSING
- qemu-aarch64, qemu-aarch64-static (no qemu-user package)
- aarch64-linux-gnu-objdump, aarch64-linux-gnu-gcc (no aarch64 binutils or cross gcc)
- gdb-multiarch

## NOT verified
- Whether host objdump can disassemble arm64 (normally no, Debian ships it x86 only)
- Whether this Ghidra 11.2 Mach-O loader handles arm64e (click_me.bin is arm64 plus arm64e Mach-O)
- General note, not tested here: qemu-user and wine run Linux and Windows binaries, they do NOT run Mach-O, so click_me can only be analysed statically

## Install commands for the USER (agents never run sudo)
sudo apt install qemu-user binutils-aarch64-linux-gnu gdb-multiarch libc6-arm64-cross
sudo apt install gcc-aarch64-linux-gnu   # only if arm64 test builds are needed

## Use
- frida: ~/ctf-env/bin/frida-ps, frida-trace (full path)
- Ghidra headless: env -u DISPLAY JAVA_TOOL_OPTIONS=-Djava.awt.headless=true /opt/ghidra/support/analyzeHeadless
