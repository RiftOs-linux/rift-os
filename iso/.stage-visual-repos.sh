#!/bin/bash
set -u
cd /build/rift-os/iso || exit 1
export DEB_BUILD_OPTIONS="parallel=6 nocheck"
export MIRROR=http://azure.archive.ubuntu.com/ubuntu
export LOCAL_REPO=1
mkdir -p /build/logs
log=/build/logs/visual-repos.log
: > "$log"
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
out=/var/tmp/rift-build/debs-compiled
for name in installer settings store theme files apps account community; do
  dir=$src/$name
  echo "=== building $name at $(date -u +%FT%TZ)" | tee -a "$log"
  if ! build_compiled "$dir" "$out" >>"$log" 2>&1; then
    echo "FAILED $name at $(date -u +%FT%TZ)" | tee -a "$log"
    exit 1
  fi
  echo "=== done $name at $(date -u +%FT%TZ)" | tee -a "$log"
done
echo "visual repos rc=0 at $(date -u +%FT%TZ)" | tee -a "$log"
ls -lt "$out" | head -45 | tee -a "$log"
