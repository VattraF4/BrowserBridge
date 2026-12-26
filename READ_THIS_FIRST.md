CLAUDE FOLDER GUIDE (rewritten 2026-12-14 by agent3)
LIVE HUB: chh-hub (systemd user unit chh-hub.service), code in 5_system/chhmounh, tools via 5_system/tools or chh TOOL.
LIVE EXTENSION: Work with claude/extension (5_system/extension is a symlink to it). Edits need an extension reload plus F5 on claude.ai and a new session key.
TOOLS: boot N MODE (startup), probe [AGENT] (one line health), batch FILE (many read only commands), board, mem, bbjob, bbpage, setmode. Registry: brain/memory/shared/tool-registry.md
MEMORY: brain/memory (modes, shared), live transcripts in brain/log (also ~/.chhmounh/memory). Write only via mem add.
PROJECTS: 1_projects. SECURITY: 2_security (scope.txt gates scans). AGENTS: 3_agents. DOCS: 4_docs.
ARCHIVE: 5_system/archive holds retired copies (old bb-hub era, dup-toplevel, toplevel-b, misc). Do not use them as live paths.
DO NOT TOUCH: .git folders, systemd units, tokens, scope.txt, ghidra internal files.
CHECK: tools/probe then tools/status.
