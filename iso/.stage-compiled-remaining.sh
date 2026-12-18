#!/bin/bash
# Build the compiled packages that are still missing, reusing the kept
# /srv/resolute-dev tree and the packages already in debs-compiled.
set -u
cd /build/rift-os/iso || exit 1
export DEB_BUILD_OPTIONS="parallel=6"
export MIRROR=http://azure.archive.ubuntu.com/ubuntu
export LOCAL_REPO=1
mkdir -p /build/logs
log=/build/logs/compiled-remaining.log
source <(sed '/^\[ "\$(id -u)" = 0 \] ||/,$d' build.sh)
out=/var/tmp/rift-build/debs-compiled
for dir in "$src/theme" "$src/archive" "$src/files" "$src/apps" "$src/account" "$src/community" "$here/packages/rift-scx"; do
    echo "=== building $(basename "$dir") at $(date -u +%FT%TZ)" | tee -a "$log"
    if ! build_compiled "$dir" "$out" >>"$log" 2>&1; then
        echo "FAILED $(basename "$dir") at $(date -u +%FT%TZ)" | tee -a "$log"
        echo "remaining compiled rc=1 at $(date -u +%FT%TZ)" | tee -a "$log"
        exit 1
    fi
    echo "=== done $(basename "$dir") at $(date -u +%FT%TZ)" | tee -a "$log"
done
echo "remaining compiled rc=0 at $(date -u +%FT%TZ)" | tee -a "$log"
ls -1 "$out" | tee -a "$log"
