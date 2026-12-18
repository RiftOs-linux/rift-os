#!/bin/bash
set -euo pipefail
cd /build/rift-os/iso
export LOCAL_REPO=1
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
mount_chroot
pat='(grub-theme-rift|plymouth-theme-rift|rift-cursor-theme|rift-icon-theme|rift-polkit-agent|rift-shell|rift-sound-theme|rift-style|rift-theme|sddm-theme-rift)_'
mapfile -t DEBS < <(find /var/tmp/rift-build/debs-compiled -maxdepth 1 -name '*.deb' -newermt '2026-12-16 22:40:00' | grep -E "/${pat}" | sort)
echo "installing ${#DEBS[@]} theme debs:"
printf '  %s\n' "${DEBS[@]##*/}"
rm -rf "$root/tmp/theme-debs"; mkdir -p "$root/tmp/theme-debs"
cp "${DEBS[@]}" "$root/tmp/theme-debs/"
in_root sh -c 'dpkg -i /tmp/theme-debs/*.deb'
rm -rf "$root/tmp/theme-debs"
in_root dpkg --configure -a
in_root dpkg --audit
in_root update-initramfs -u -k all
in_root update-desktop-database -q /usr/share/applications 2>/dev/null || true
for t in Rift Rift-Dark hicolor; do
  [ -d "$root/usr/share/icons/$t" ] && in_root gtk-update-icon-cache -q -t -f "/usr/share/icons/$t" || true
done
cp /var/tmp/rift-build/debs-compiled/rift-hyprland_1.0.17+rift1_*.deb /var/tmp/rift-build/debs-compiled/rift-plasma-standard_1.0.17+rift1_*.deb /var/tmp/rift-build/desktops/
(cd /var/tmp/rift-build/desktops && dpkg-scanpackages --multiversion . /dev/null > Packages 2>/dev/null)
echo '=== check cursor target.svg installed hashes'
find "$root/usr/share/icons" -path '*cursors_scalable/target/target.svg' -exec sha256sum {} \;
echo '=== check_image'
check_image
umount_chroot
echo "install theme rc=0 at $(date -u +%FT%TZ)"
