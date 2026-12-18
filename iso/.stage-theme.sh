#!/bin/bash
# Install the repacked plymouth theme into the image chroot and rebuild its
# initramfs, then re-squash the ISO (no bootstrap, no package rebuilds).
set -euo pipefail
cd /build/rift-os/iso
source <(sed '/^\[ "\$(id -u)" = 0 \] ||/,$d' build.sh)
deb=/var/tmp/rift-build/debs/plymouth-theme-rift_1.0.17+rift1_all.deb
mount_chroot
cp "$deb" "$root/tmp/plymouth-theme-rift.deb"
in_root dpkg -i /tmp/plymouth-theme-rift.deb || in_root apt-get -f install -y
in_root update-initramfs -u -k all
rm -f "$root/tmp/plymouth-theme-rift.deb"
echo '=== installed theme files'
ls "$root/usr/share/plymouth/themes/rift" | grep -c 'logo-l'
echo '=== initrd'
ls -lh "$root"/boot/initrd.img-*
in_root lsinitramfs "/boot/initrd.img-$(ls "$root/boot" | sed -n 's/^vmlinuz-//p' | sort -V | tail -1)" | grep 'plymouth/themes/rift/logo-l' | head
umount_chroot
