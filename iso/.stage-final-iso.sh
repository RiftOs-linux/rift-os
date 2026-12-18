#!/bin/bash
# Final ISO: the image now carries the updated boot theme and the Rift kernel
# packages.  Rebuild the ISO from the chroot (no bootstrap, no packages).
set -euo pipefail
cd /build/rift-os/iso
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
export SQUASHFS_PROCS=8
export GNUPGHOME=/root/rift-secrets/gnupg-rift
date -u
make_iso
echo "final iso rc=0 at $(date -u +%FT%TZ)"
ls -lh "$OUT"/*.iso "$OUT"/*.sha256* 2>/dev/null || true
