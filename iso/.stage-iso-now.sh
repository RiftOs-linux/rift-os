#!/bin/bash
# Re-squash the ISO from the current image chroot (theme update only).
set -euo pipefail
cd /build/rift-os/iso
source <(sed '/^\[ "\$(id -u)" = 0 \] ||/,$d' build.sh)
make_iso
echo "iso rc=0 at $(date -u +%FT%TZ)"
ls -lh "$iso/out"/*.iso "$iso/out"/*.sha256 2>/dev/null
