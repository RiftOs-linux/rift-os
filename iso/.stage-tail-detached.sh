#!/bin/bash
set -u
cd /build/rift-os/iso || exit 1
export DEB_BUILD_OPTIONS="parallel=6 nocheck"
export MIRROR=http://azure.archive.ubuntu.com/ubuntu
export LOCAL_REPO=1
mkdir -p /build/logs
log=/build/logs/visual-tail.log
source <(sed '/^\[ "$(id -u)" = 0 \] ||/,$d' build.sh)
out=/var/tmp/rift-build/debs-compiled
mark=/var/tmp/rift-build/visual-build-start.marker
touch -d '2026-12-16 20:13:45' "$mark"
fresh() {
  [ -n "$(find "$out" -maxdepth 1 -name "$1" -newer "$mark" -print -quit 2>/dev/null)" ]
}
wait_idle() {
  local i
  for i in $(seq 1 2880); do
    if ! pgrep -f '\.stage-visual-repos\.sh' >/dev/null 2>&1 \
       && ! pgrep -f 'dpkg-buildpackage' >/dev/null 2>&1 \
       && ! pgrep -f 'dh binary' >/dev/null 2>&1 \
       && ! pgrep -f 'ninja' >/dev/null 2>&1; then
      return 0
    fi
    sleep 15
  done
  return 1
}
echo "tail watcher started $(date -u +%FT%TZ)" >>"$log"
wait_idle || { echo "timed out waiting for main build to go idle" >>"$log"; touch /var/tmp/rift-build/TAIL_FAILED; exit 1; }
for m in /srv/resolute-dev/dev/pts /srv/resolute-dev/proc; do
  mountpoint -q "$m" && umount -l "$m" 2>/dev/null || true
done
echo "main build idle $(date -u +%FT%TZ)" >>"$log"
check() { # name pattern
  if fresh "$2"; then
    echo "already fresh: $1" >>"$log"
    return 1
  fi
  return 0
}
build_one() { # name
  local name=$1
  wait_idle || { echo "busy before $name" >>"$log"; touch /var/tmp/rift-build/TAIL_FAILED; exit 1; }
  echo "=== tail building $name at $(date -u +%FT%TZ)" >>"$log"
  if ! build_compiled "$src/$name" "$out" >>"$log" 2>&1; then
    echo "=== tail FAILED $name at $(date -u +%FT%TZ)" >>"$log"
    touch /var/tmp/rift-build/TAIL_FAILED
    exit 1
  fi
  echo "=== tail done $name at $(date -u +%FT%TZ)" >>"$log"
}
check settings 'rift-settings_2.0.0+rift1_*.deb' && build_one settings
check store 'rift-store_2.0.2+rift1_*.deb' && check store2 'rift-windows-ui_2.0.2+rift1_*.deb' && build_one store
check theme 'rift-theme_1.0.17+rift1_*.deb' && check theme2 'plymouth-theme-rift_1.0.17+rift1_*.deb' && build_one theme
check files 'rift-files_25.12.3+rift20_*.deb' && build_one files
check apps 'rift-app-identity_1.0.3+rift1_*.deb' && build_one apps
check account 'rift-account_1.0.2+rift1_*.deb' && build_one account
check community 'rift-community_1.0.3+rift1_*.deb' && build_one community
echo "tail rc=0 at $(date -u +%FT%TZ)" >>"$log"
touch /var/tmp/rift-build/TAIL_DONE
