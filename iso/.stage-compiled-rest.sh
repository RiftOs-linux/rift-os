#!/bin/bash
# Build account, community and scx from the kept devroot.
set -u
cd /build/rift-os/iso || exit 1
export DEB_BUILD_OPTIONS="parallel=6"
export MIRROR=http://azure.archive.ubuntu.com/ubuntu
export LOCAL_REPO=1
mkdir -p /build/logs
log=/build/logs/compiled-rest.log
source <(sed '/^\[ "\$(id -u)" = 0 \] ||/,$d' build.sh)
out=/var/tmp/rift-build/debs-compiled
for name in account community scx; do
    case $name in
        scx) dir=$here/packages/rift-scx ;;
        *) dir=$src/$name ;;
    esac
    echo "=== building $name at $(date -u +%FT%TZ)" | tee -a "$log"
    if ! build_compiled "$dir" "$out" >>"$log" 2>&1; then
        echo "FAILED $name at $(date -u +%FT%TZ)" | tee -a "$log"
        echo "rest compiled rc=1 at $(date -u +%FT%TZ)" | tee -a "$log"
        exit 1
    fi
    echo "=== done $name at $(date -u +%FT%TZ)" | tee -a "$log"
done
echo "rest compiled rc=0 at $(date -u +%FT%TZ)" | tee -a "$log"
ls -1 "$out" | tee -a "$log"
