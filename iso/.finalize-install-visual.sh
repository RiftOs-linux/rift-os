#!/bin/bash
set -euo pipefail
cd /build/rift-os/iso
export LOCAL_REPO=1
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
mount_chroot
echo '=== purge packages not present in pre-install live chroot'
in_root dpkg --purge rift-community rift-hyprland rift-plasma-standard xdg-desktop-portal-rift
in_root dpkg --configure -a
in_root dpkg --audit
echo '=== refresh caches / initramfs'
in_root update-initramfs -u -k all
in_root fc-cache -f >/dev/null 2>&1 || true
in_root update-desktop-database -q /usr/share/applications 2>/dev/null || true
for t in Rift Rift-Dark hicolor; do
  [ -d "$root/usr/share/icons/$t" ] && in_root gtk-update-icon-cache -q -t -f "/usr/share/icons/$t" || true
done
echo '=== refresh offline desktop pool'
cp /var/tmp/rift-build/debs-compiled/rift-hyprland_1.0.17+rift1_*.deb /var/tmp/rift-build/debs-compiled/rift-plasma-standard_1.0.17+rift1_*.deb /var/tmp/rift-build/desktops/
(cd /var/tmp/rift-build/desktops && dpkg-scanpackages --multiversion . /dev/null > Packages 2>/dev/null)
grep -qx 'Package: rift-hyprland' /var/tmp/rift-build/desktops/Packages
grep -qx 'Package: rift-plasma-standard' /var/tmp/rift-build/desktops/Packages
echo '=== installed Rift versions'
in_root dpkg-query -W -f='${Package} ${Version}\n' | grep -E '^(rift-|qml6-module-org-rift|calamares-settings-rift|sddm-theme-rift|grub-theme-rift|plymouth-theme-rift|xdg-desktop-portal-rift)' | sort
echo '=== check_image'
check_image
umount_chroot
echo "finalize visual rc=0 at $(date -u +%FT%TZ)"
