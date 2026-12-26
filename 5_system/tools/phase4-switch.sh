#!/usr/bin/env bash
# phase4-switch: status | prepare | rollback --yes. rollback drops all agents.
U=$HOME/.config/systemd/user/bb-hub.service; M=$HOME/.config/google-chrome/NativeMessagingHosts/com.browserbridge.bridge.json; B=$HOME/Claude/.runtime/phase4
case "$1" in
status) ls -l "$B" 2>&1 | head -n 8; systemctl --user is-active bb-hub; grep -a ExecStart "$U";;
prepare) mkdir -p "$B" && cp -n "$U" "$B/bb-hub.service" && cp -n "$M" "$B/manifest.json" && echo prepared;;
rollback) [ "$2" = --yes ] || { echo "needs --yes (drops all agents)"; exit 2; }; [ -f "$B/bb-hub.service" ] && [ -f "$B/manifest.json" ] || { echo "no backups, run prepare first"; exit 3; }; cp "$B/bb-hub.service" "$U" && cp "$B/manifest.json" "$M" && systemctl --user daemon-reload && systemctl --user restart bb-hub && echo rolled-back;;
stubs-list) for f in *.py; do [ -f "$f.bak-rust" ] && grep -aq chhmuonh "$f" && echo "${f%.py}"; done;;
stubs-revert) [ "$2" = --yes ] || { echo "needs --yes"; exit 2; }; for f in *.py; do [ -f "$f.bak-rust" ] && grep -aq chhmuonh "$f" && python3 mkstub.py --revert "${f%.py}"; done;;
*) echo "usage: phase4-switch status|prepare|rollback --yes|stubs-list|stubs-revert --yes"; exit 2;;
esac
