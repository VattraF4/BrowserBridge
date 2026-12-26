#!/bin/sh
# Telegram in a bwrap sandbox. Usage: telegram-sandbox.sh [--test]
H="$HOME"; R="${XDG_RUNTIME_DIR:-/run/user/1000}"
mkdir -p "$H/Downloads/Telegram"
if [ "$1" = "--test" ]; then set -- /bin/ls -A "$H" "$H/.ssh" "$H/Claude"; fi
if [ $# -eq 0 ]; then set -- "$H/Telegram/Telegram"; fi
exec bwrap --unshare-all --share-net --die-with-parent --new-session --unsetenv DISPLAY \
 --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/sbin /sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
 --ro-bind /etc /etc --proc /proc --dev /dev --dev-bind-try /dev/dri /dev/dri --tmpfs /tmp --tmpfs "$R" \
 --ro-bind "$H/Telegram" "$H/Telegram" \
 --bind "$H/.local/share/TelegramDesktop" "$H/.local/share/TelegramDesktop" \
 --bind "$H/Downloads/Telegram" "$H/Downloads/Telegram" \
 --ro-bind-try "$R/wayland-0" "$R/wayland-0" --bind-try "$R/pulse" "$R/pulse" --ro-bind-try "$R/pipewire-0" "$R/pipewire-0" \
 --setenv HOME "$H" --setenv XDG_RUNTIME_DIR "$R" --setenv WAYLAND_DISPLAY wayland-0 --setenv QT_QPA_PLATFORM wayland \
 "$@"
