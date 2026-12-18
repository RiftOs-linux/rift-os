#!/bin/bash
set -euo pipefail
cd /build/rift-os/iso
export LOCAL_REPO=1
export DEB_BUILD_OPTIONS="parallel=6 nocheck"
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
mount_chroot
if [ -z "$(ls -A "$root/tmp/visual-debs" 2>/dev/null || true)" ]; then
  mkdir -p "$root/tmp/visual-debs"
  mapfile -t NEWDEBS < <(find /var/tmp/rift-build/debs-compiled -maxdepth 1 -name '*.deb' -newermt '2026-12-16 20:13:45' | sort)
  echo "fresh debs: ${#NEWDEBS[@]}"
  cp "${NEWDEBS[@]}" "$root/tmp/visual-debs/"
fi
echo "staged debs: $(ls "$root/tmp/visual-debs" | wc -l)"
in_root sh -c 'dpkg -i /tmp/visual-debs/*.deb'
rm -rf "$root/tmp/visual-debs"
in_root dpkg --configure -a
in_root update-initramfs -u -k all
in_root fc-cache -f >/dev/null 2>&1 || true
in_root update-desktop-database -q /usr/share/applications 2>/dev/null || true
for t in Rift Rift-Dark hicolor; do
  [ -d "$root/usr/share/icons/$t" ] && in_root gtk-update-icon-cache -q -t -f "/usr/share/icons/$t" || true
done
# Refresh the offline desktop pool with the rebuilt theme packages
cp /var/tmp/rift-build/debs-compiled/rift-hyprland_1.0.17+rift1_*.deb /var/tmp/rift-build/debs-compiled/rift-plasma-standard_1.0.17+rift1_*.deb /var/tmp/rift-build/desktops/
(cd /var/tmp/rift-build/desktops && dpkg-scanpackages --multiversion . /dev/null > Packages 2>/dev/null)
grep -qx 'Package: rift-hyprland' /var/tmp/rift-build/desktops/Packages
grep -qx 'Package: rift-plasma-standard' /var/tmp/rift-build/desktops/Packages
echo '=== installed Rift versions'
in_root dpkg-query -W -f='${Package} ${Version}\n' | grep -E '^(rift-|qml6-module-org-rift|calamares-settings-rift|sddm-theme-rift|grub-theme-rift|plymouth-theme-rift|xdg-desktop-portal-rift)' | sort
echo '=== check_image'
check_image
umount_chroot
echo "install visual rc=0 at $(date -u +%FT%TZ)"
