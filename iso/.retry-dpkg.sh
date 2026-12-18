#!/bin/bash
set -u
cd /build/rift-os/iso
export LOCAL_REPO=1
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
mount_chroot
echo '=== dpkg -i retry with log'
in_root dpkg -i /tmp/visual-debs/*.deb > /var/tmp/rift-build/backups/visual-install-dpkg.log 2>&1
rc=$?
echo "dpkg rc=$rc"
echo '--- last 40 lines of log'
tail -40 /var/tmp/rift-build/backups/visual-install-dpkg.log
echo '--- error lines'
grep -iE 'error|conflict|overwrite|depends|downgrad' /var/tmp/rift-build/backups/visual-install-dpkg.log | head -30
umount_chroot
