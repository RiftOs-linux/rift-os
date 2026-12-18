#!/bin/bash
# Build the Rift image stages from debs already staged in $WORK/debs,
# without rebuilding the packages. This is iso/build.sh's own code, with
# only the main dispatch removed so build_packages is not repeated.
set -euo pipefail
cd /build/rift-os/iso
export LOCAL_REPO=1
export DESKTOP_DEBS=/build/rift-os/desktop/out
export WINE_DEBS=/build/rift-os/wine/out
export PROTON_DEBS=/var/tmp/rift-build/debs-proton
export KERNEL_DEBS=/build/rift-os/kernel/out
source <(sed '/^\[ "\$(id -u)" = 0 \] ||/,$d' build.sh)

bootstrap
configure_apt
install_system
mount_chroot
check_image
gather_desktop_pool
umount_chroot
clean_image
make_iso
