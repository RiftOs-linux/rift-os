#!/bin/bash
exec > /var/tmp/rift-build/backups/retry-dpkg-run.log 2>&1
set -x
cd /build/rift-os/iso
export LOCAL_REPO=1
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
mount_chroot
in_root dpkg -i /tmp/visual-debs/*.deb
echo "DPKG_RC=$?"
umount_chroot
echo DONE
