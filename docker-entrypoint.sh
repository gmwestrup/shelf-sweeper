#!/bin/sh
# Run as PUID:PGID (so copied books belong to your NAS user), with UMASK for new files.
set -e
umask "${UMASK:-002}"
mkdir -p "${CONFIG_DIR:-/config}"
if [ "${PUID:-0}" != "0" ]; then
  chown "${PUID}:${PGID:-0}" "${CONFIG_DIR:-/config}" 2>/dev/null || true
  exec setpriv --reuid="${PUID}" --regid="${PGID:-0}" --clear-groups "$@"
fi
exec "$@"
