#!/bin/sh
# usage: CTFPW=password ctfssh.sh HOST PORT USER COMMAND...
h=$1; p=$2; u=$3; shift 3
SSHPASS="$CTFPW" exec sshpass -e ssh -p "$p" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 -o PreferredAuthentications=password,keyboard-interactive "$u@$h" "$@" </dev/null
