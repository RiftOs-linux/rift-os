#!/bin/bash
set -u
cd /build/rift-os/iso
export DEB_BUILD_OPTIONS="parallel=6 nocheck"
export MIRROR=http://azure.archive.ubuntu.com/ubuntu
export LOCAL_REPO=1
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
log=/build/logs/rebuild-theme-cursor.log
echo "=== rebuilding theme at $(date -u +%FT%TZ)" > "$log"
if build_compiled "$src/theme" /var/tmp/rift-build/debs-compiled >>"$log" 2>&1; then
  echo "=== done theme at $(date -u +%FT%TZ)" >> "$log"
  echo OK
else
  echo "=== FAILED theme at $(date -u +%FT%TZ)" >> "$log"
  echo FAILED
  exit 1
fi
