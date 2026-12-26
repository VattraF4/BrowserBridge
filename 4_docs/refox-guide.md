# ReFOX guide (headless Ghidra)

- ReFOX (Headless Ghidra 11.2 Server, read-only, `~/Claude/5_system/refox`, see `refox/SPEC.md`):
  - Server: `python3 ~/Claude/5_system/refox/client/refox_server.py start BINARY [--name N] | stop | status` (~8s startup; always stop when done; never edit `refox/originals/`).
  - Query: `python3 ~/Claude/5_system/refox/client/refox.py --doc PROG_NAME METHOD key=val` (`ping`, `shutdown`, `analyze_function` need no `--doc`; methods: `list_segments`, `imports`, `search_procedures pattern=.* mode=regex case_sensitive=true` [no limit param], `procedure_assembly procedure=ADDR`, `analyze_function procedure=FUN_xxx`). Use address, not name, for external procedures.
  - Binary Diffing: Run second server with `REFOX_RUN=FOLDER`, then compare with `refox_diff.py` or `refox_codediff.py` using `REFOX_RUN_A` and `REFOX_RUN_B` (exit 0 same, 1 differs, 2 error).
