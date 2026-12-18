#!/bin/bash
set -euo pipefail
cd /build/rift-os/iso
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
install -d "$root/usr/share/rift/kernel/debs"
for deb in /build/rift-os/kernel/out/linux-image-*-rift_*.deb \
           /build/rift-os/kernel/out/linux-headers-*-rift_*.deb \
           /build/rift-os/kernel/out/linux-modules-nvidia-*-rift_*.deb; do
    [ -e "$deb" ] || continue
    case "$deb" in *-dbg_*|*\**) continue ;; esac
    install -m644 "$deb" "$root/usr/share/rift/kernel/debs/"
done
echo "=== kernel debs in image"
ls -lh "$root/usr/share/rift/kernel/debs"
mount_chroot
check_image
umount_chroot
