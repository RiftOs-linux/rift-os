#!/bin/bash
#
# Builds the Rift OS live ISO.
#
#   sudo ./build.sh                 everything
#   sudo ./build.sh packages        only rebuild and republish the Rift packages
#   sudo ./build.sh iso             only redo the ISO from the existing tree
#   sudo ./build.sh compiled        only build the compiled packages, to test them
#
# Runs on a Debian 13 build machine with mmdebstrap, aptly, xorriso,
# squashfs-tools and mtools. The other Rift repos (theme, installer) are
# expected next to this one. Output goes to $OUT (default ./out).
# KERNEL_DEBS=<folder> puts the Rift kernel built by the kernel repo into
# the image, so Settings can switch to it without a network.
# WINE_DEBS=<folder> brings rift-wine, built by the wine repo (./build.sh
# there, out/, the default). rift-windows-apps depends on it, and a Wine
# build takes far longer than an image, so it is made on its own and the
# image refuses to go on without it.
# DESKTOP_DEBS=<folder> brings the Rift desktop packages built by the
# desktop repo (./build.sh there, out/). The image INSTALLS these, unlike
# the kernel, which it only carries: the shell package holds the default
# layout and the desktop's own bindings, and the look-and-feel package no
# longer does. Without them a new account starts with no taskbar, so the
# build refuses to go on rather than make such an image.
#
# What it does:
#   1. builds the Rift .debs and publishes them in the signed apt repo
#   2. bootstraps resolute with mmdebstrap and installs the desktop
#   3. cleans the tree up, packs it into casper's squashfs
#   4. lays out the ISO with the Microsoft-signed shim, a MOK-signed
#      standalone UEFI GRUB and a MOK-signed kernel, and writes a UEFI
#      hybrid image with xorriso

set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
src=$(dirname "$here")
version=$(cat "$here/VERSION")
stamp=$(date +%Y%m%d)

OUT=${OUT:-$here/out}
WORK=${WORK:-/var/tmp/rift-build}
MIRROR=${MIRROR:-http://archive.ubuntu.com/ubuntu}
PROXY=${PROXY-http://127.0.0.1:3142}       # apt-cacher-ng, empty to skip
LOCAL_REPO=${LOCAL_REPO:-0}                 # 1: no aptly, packages go in straight
DESKTOP_DEBS=${DESKTOP_DEBS:-}              # the Rift desktop packages, see above
WINE_DEBS=${WINE_DEBS:-$src/wine/out}       # rift-wine, see above
PROTON_DEBS=${PROTON_DEBS:-}                # rift-proton, see add_proton_debs
# no cache running here: go to the mirror directly
if [ -n "$PROXY" ] && ! curl -fs -o /dev/null --max-time 3 "$PROXY/acng-report.html"; then
    PROXY=""
fi
SUITE=resolute
# named on purpose: mmdebstrap only guesses it when distro-info-data
# happens to be installed on the build machine
UBUNTU_KEYRING=/usr/share/keyrings/ubuntu-archive-keyring.gpg
GPG_KEY=${GPG_KEY:-2AAD1A3DB8D6B66D06887165C7173415BDE2E855}  # signing subkey of the archive key
# The ISO's own Secure Boot MOK: generated once (RSA-2048), reused by later
# builds so each PC enrolls it only once. MOK.der is shipped on the ISO and
# ESP; MOK.priv/MOK.pem stay here.
MOK_DIR=${MOK_DIR:-/root/rift-secrets}
# This was `export GNUPGHOME=...`, and exporting it broke the build.
#
# It is wanted by exactly one step -- signing the ISO's .sha256 -- and the
# default names the owner's key home, which does NOT exist on a build machine.
# Exported, it reached every subprocess of the whole build, and gpg refuses to
# START when GNUPGHOME names a directory that is not there:
#
#     gpg: Fatal: /var/lib/rift-release/gnupg: directory does not exist!   rc=2
#
# That is fatal even for `--show-keys`, which reads nothing but the file it is
# handed. So any gpg ANYWHERE in the build failed -- and on 2026-11-07 that
# was rift-update's own keyring tests, in a package that has nothing to do
# with signing. The image could not be built at all.
#
# It is therefore NOT exported: the two steps that sign set it per command.
# `|| true`: a missing release.local.conf is normal, and with `pipefail`
# the failed sed would otherwise abort the whole build before it starts.
GPG_HOME=${GNUPGHOME:-$(sed -n 's/^GNUPGHOME=//p' "$here/tools/release.local.conf" "$here/tools/release.conf" 2>/dev/null | head -n 1 || true)}
unset GNUPGHOME

root=$WORK/chroot
devroot=${DEVROOT:-/srv/resolute-dev}       # resolute tree for compiled packages
iso=$WORK/iso
# VERSION and release-names are the one place the release people read is
# written; tools/release_name.py writes it into os-release, Rift Setup and
# the rest. Refuse to build an image where one of them says something else.
python3 -B "$here/tools/release_name.py" --check ||
    { echo "build.sh: the release is not the same everywhere (tools/release_name.py --write)" >&2; exit 1; }
# VERSION is what people read ("0.5 Beta"); files and labels get it
# squeezed: rift-0.5-beta-<date>-amd64.iso, volume RIFT_0_5_BETA.
# The release name (release-names) is only in os-release and friends.
name=rift-$(tr 'A-Z ' 'a-z-' <<<"$version")-$stamp-amd64
volume=$(tr 'a-z. ' 'A-Z__' <<<"RIFT $version")

say() { printf '\n\033[1;35m==>\033[0m %s\n' "$*"; }
die() { printf 'build.sh: %s\n' "$*" >&2; exit 1; }

# The Rift desktop packages are needed as soon as the look-and-feel package
# has stopped carrying a default layout: from then on the shell package is
# the only place a new account's desktop comes from. Reading the theme tree
# rather than a flag keeps the two in step by itself -- put a layout back
# there and this relaxes on its own.
desktop_debs_needed() {
    ! ls -d "$src"/theme/lookandfeel/*/contents/layouts >/dev/null 2>&1
}

add_desktop_debs() {
    local debs=$1 deb found=0
    if [ -n "$DESKTOP_DEBS" ]; then
        for deb in "$DESKTOP_DEBS"/*+rift*.deb; do
            [ -e "$deb" ] || continue
            case "$deb" in *-dbgsym_*|*.ddeb) continue ;; esac
            cp "$deb" "$debs/"
            found=$((found + 1))
        done
    fi
    if [ "$found" -eq 0 ] && desktop_debs_needed; then
        die "the Rift desktop packages are missing, and this image must not be built without them.
    rift/theme ships no look-and-feel layout any more, so a new account would be
    handed no desktop layout at all and would start with no taskbar. Build them
    and pass the folder:
        (cd $src/desktop && ./build.sh) && DESKTOP_DEBS=$src/desktop/out $0 $*"
    fi
    [ "$found" -eq 0 ] || echo "$found Rift desktop package(s) added"
}

add_wine_debs() {
    local debs=$1 deb found=0
    # rift-wine comes in parts (rift-wine-i386, -mono, ...); take them all
    for deb in "$WINE_DEBS"/rift-wine*_*.deb; do
        [ -e "$deb" ] || continue
        cp "$deb" "$debs/"
        case ${deb##*/} in rift-wine_*) found=$((found + 1)) ;; esac
    done
    [ "$found" -gt 0 ] || die "rift-wine is missing: rift-windows-apps needs it. Build it and pass the folder:
        (cd $src/wine && ./build.sh) && WINE_DEBS=$src/wine/out $0 $*"
    echo "rift-wine added"
}

# rift-gaming depends on rift-proton, built from GE-Proton in its own
# container (packages/rift-proton, hours and ~80 GB): like rift-wine, it is
# made apart and dropped in PROTON_DEBS; the image refuses to go on without it.
add_proton_debs() {
    local debs=$1 deb found=0
    for deb in "$PROTON_DEBS"/rift-proton_*.deb; do
        [ -e "$deb" ] || continue
        cp "$deb" "$debs/"
        found=$((found + 1))
    done
    [ "$found" -gt 0 ] || die "rift-proton is missing: rift-gaming needs it. Build it (packages/rift-proton) and pass the folder in PROTON_DEBS"
    echo "rift-proton added"
}

# The image must hold the very file apt is offered for a version it already
# has. A package whose version did not move (rift-account, rift-archive,
# rift-scx) is built again by every image build, and the new build is never
# the same file: apt then knows two packages under one version, and the
# first check of a fresh install offered them as updates, a restart included
# (1.0 Beta Sundog on VM 130, 2026-11-20: "rift-account 0.5.4~beta1 ->
# 0.5.4~beta1", "rift-scx 1.1.4-1 -> 1.1.4-1"). PUBLISHED_DEBS=<folder> holds
# the .deb files of the published archive: a build of a package, version and
# architecture found there is replaced by the published file. A package
# whose code changed without a new version is publish-repo's to refuse; here
# it is named, so the build log says the image keeps the published one.
PUBLISHED_DEBS=${PUBLISHED_DEBS:-}
prefer_published() {
    local debs=$1 f pub key n=0
    [ -n "$PUBLISHED_DEBS" ] && [ -d "$PUBLISHED_DEBS" ] || return 0
    local -A have=()
    for pub in "$PUBLISHED_DEBS"/*.deb; do
        [ -e "$pub" ] || continue
        key=$(dpkg-deb --showformat='${Package} ${Version} ${Architecture}' -W "$pub") || continue
        have[$key]=$pub
    done
    for f in "$debs"/*.deb; do
        [ -e "$f" ] || continue
        key=$(dpkg-deb --showformat='${Package} ${Version} ${Architecture}' -W "$f") || continue
        pub=${have[$key]:-}
        [ -n "$pub" ] || continue
        cmp -s "$f" "$pub" && continue
        cp "$pub" "$f"
        n=$((n + 1))
        echo "  already published at this version, the published file is used: ${f##*/}"
    done
    echo "$n package(s) taken from the published archive"
}

# ---------------------------------------------------------------- packages

# Packages with compiled code are built against resolute's libraries, in
# a resolute tree of their own; the plain ones are built on the host.
# archive comes before files, which builds against librift-archive-dev
# account: rift-desktop depends on rift-account (Rift account, since 0.5.4)
# rift-scx (game mode's scheduler) needs packages/rift-scx/upstream, which
# fetch-scx.sh fills once; the build itself does not touch the network.
compiled_sources() { echo "$src/installer $src/settings $src/store $src/theme $src/archive $src/files $src/apps $src/account $src/community $here/packages/rift-scx"; }

make_devroot() {
    [ -x "$devroot/usr/bin/dpkg-buildpackage" ] && return
    say "Creating the resolute build tree"
    nothing_mounted_under "$devroot"
    rm -rf "${devroot:?}"
    local aptopt=()
    [ -n "$PROXY" ] && aptopt=(--aptopt="Acquire::http::Proxy \"$PROXY\"")
    mmdebstrap --mode=root --variant=buildd --keyring="$UBUNTU_KEYRING" \
        --components="main restricted universe multiverse" \
        --include=ca-certificates,debhelper,fakeroot,dpkg-dev \
        "${aptopt[@]}" $SUITE "$devroot" "$MIRROR" \
        "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] $MIRROR $SUITE-updates main restricted universe multiverse"
}

build_compiled() {
    local dir=$1 out=$2 name
    name=$(basename "$dir")
    make_devroot
    rm -rf "${devroot:?}/build"
    mkdir -p "$devroot/build"
    cp -a "$dir" "$devroot/build/"
    # what this pass already built is a package source too: files needs
    # librift-archive-dev, which no Ubuntu mirror has
    mkdir -p "$devroot/build/local"
    cp "$out"/*.deb "$devroot/build/local/" 2>/dev/null || true
    # Files keeps its own copy of the org.rift.ui colour table; its test
    # compares it with the theme's only when it can load the theme's QML.
    cp -a "$src/theme/qml" "$devroot/build/theme-qml"
    # the tree may have been made on another machine: use this one's DNS
    cp -L /etc/resolv.conf "$devroot/etc/resolv.conf"
    mount -t proc proc "$devroot/proc"
    # A package test may need a terminal: rift-settings drives passwd on a
    # pty. mmdebstrap leaves dev/pts empty, so forkpty() failed with "out of
    # pty devices" and three of its tests went red here while they passed in
    # every other build tree (2026-11-08). A new devpts instance of its own,
    # never the host's ptys.
    mount -t devpts -o newinstance,ptmxmode=0666,mode=0620 devpts "$devroot/dev/pts"
    # `env -i` WIPES the environment, so anything the caller set has to be
    # named again here. DEB_BUILD_OPTIONS was missing until 2026-11-05: the
    # job count asked for had no effect at all on the packages that actually
    # have code to compile, and nothing said so -- not a warning, not a line
    # in the log. The build simply ran unbounded.
    # And bounding make is NOT enough. `-flto=auto`, which Ubuntu's default
    # CXXFLAGS carry, makes GCC read nproc and fan out that many ltrans
    # processes PER LINK whenever it cannot find make's jobserver. Measured
    # 2026-11-05 on 28 cores: 51 compilers at once, 32060 MiB used on a
    # 32096 MiB VM with no swap -- the kernel killed lto1 and the build died.
    # An explicit `-flto=N` appended LAST is what stops GCC deciding alone;
    # DEB_LDFLAGS_APPEND is the one that counts, since lto1 runs at link time.
    chroot "$devroot" /usr/bin/env -i HOME=/root LANG=C.UTF-8 DEBIAN_FRONTEND=noninteractive \
        DEB_BUILD_OPTIONS="${DEB_BUILD_OPTIONS:-}" \
        DEB_CFLAGS_APPEND="${DEB_CFLAGS_APPEND:-}" \
        DEB_CXXFLAGS_APPEND="${DEB_CXXFLAGS_APPEND:-}" \
        DEB_LDFLAGS_APPEND="${DEB_LDFLAGS_APPEND:-}" \
        RIFT_THEME_QML_DIR=/build/theme-qml \
        PATH=/usr/sbin:/usr/bin:/sbin:/bin sh -ec "
            (cd /build/local && dpkg-scanpackages --multiversion . /dev/null > Packages 2>/dev/null)
            echo 'deb [trusted=yes] file:/build/local ./' > /etc/apt/sources.list.d/rift-build-local.list
            apt-get update -q
            cd /build/$name
            apt-get build-dep -y -q --no-install-recommends ./
            rm -f /etc/apt/sources.list.d/rift-build-local.list
            dpkg-buildpackage -b -us -uc
        " || { rm -f "$devroot/etc/apt/sources.list.d/rift-build-local.list"
               umount "$devroot/dev/pts"; umount "$devroot/proc"; return 1; }
    umount "$devroot/dev/pts"
    umount "$devroot/proc"
    mv "$devroot"/build/*.deb "$out/"
}

build_packages() {
    say "Building Rift packages"
    local debs=$WORK/debs pkgsrc=$WORK/pkgsrc
    rm -rf "${debs:?}" "${pkgsrc:?}"
    mkdir -p "$debs" "$pkgsrc"
    # `>/dev/null` here threw away the only diagnosis there was. Measured
    # 2026-11-07: rift-update's test step failed and the build log carried
    # nothing but `make[1]: *** [debian/rules:9: override_dh_auto_test] Error
    # 1` -- pytest reports to STDOUT, so the names of the failing tests went
    # to /dev/null while only make's stderr survived. Three faithful
    # reproductions of the same command then passed, which left no way at all
    # to tell what had failed.
    #
    # The output still must not pour into the build log: these two builds are
    # ~1500 lines of dh chatter that buried the ISO steps. So each goes to its
    # own file, and a FAILURE prints the tail of it -- a build that dies has
    # earned the right to be noisy.
    local name buildlog
    for dir in "$here/packages/rift-base" "$src/update"; do
        cp -a "$dir" "$pkgsrc/"
        name=$(basename "$dir")
        buildlog=$WORK/$name.build.log
        if ! (cd "$pkgsrc/$name" && dpkg-buildpackage -b -us -uc -tc) \
                > "$buildlog" 2>&1; then
            echo "build_packages: $name failed. Last 60 lines of $buildlog:" >&2
            tail -60 "$buildlog" >&2
            return 1
        fi
    done
    mv "$pkgsrc"/*.deb "$debs/"
    local dir
    for dir in $(compiled_sources); do
        [ -d "$dir/debian" ] && build_compiled "$dir" "$debs"
    done
    add_desktop_debs "$debs"
    add_wine_debs "$debs"
    add_proton_debs "$debs"
    prefer_published "$debs"
    ls -1 "$debs"

    if [ "$LOCAL_REPO" = 1 ]; then
        # built somewhere without the archive key: the image installs the
        # packages from a plain folder instead
        (cd "$debs" && dpkg-scanpackages --multiversion . /dev/null > Packages)
        echo "local repo ready in $debs"
        return
    fi

    say "Publishing the Rift repo"
    local snap
    snap=rift-$SUITE-$(date +%Y%m%d%H%M%S)
    aptly repo show "rift-$SUITE" >/dev/null 2>&1 ||
        aptly repo create -distribution=$SUITE -component=main "rift-$SUITE"
    aptly repo add -force-replace "rift-$SUITE" "$debs" >/dev/null
    aptly snapshot create "$snap" from repo "rift-$SUITE" >/dev/null
    if aptly publish list -raw | grep -q "^rift $SUITE\$"; then
        GNUPGHOME=$GPG_HOME aptly publish switch -force-overwrite \
            -gpg-key="$GPG_KEY" $SUITE rift "$snap" >/dev/null
    else
        GNUPGHOME=$GPG_HOME aptly publish snapshot -force-overwrite \
            -gpg-key="$GPG_KEY" -distribution=$SUITE "$snap" rift >/dev/null
    fi
    echo "published $snap"
}

# ------------------------------------------------------------------ chroot

mounted=()
mount_chroot() {
    local m
    for m in proc sys dev dev/pts run; do
        mkdir -p "$root/$m"
    done
    mount -t proc proc "$root/proc"; mounted+=("$root/proc")
    mount -t sysfs sys "$root/sys"; mounted+=("$root/sys")
    mount --bind /dev "$root/dev"; mounted+=("$root/dev")
    mount --bind /dev/pts "$root/dev/pts"; mounted+=("$root/dev/pts")
    mount -t tmpfs tmpfs "$root/run"; mounted+=("$root/run")
}

umount_chroot() {
    local i
    for (( i=${#mounted[@]}-1; i>=0; i-- )); do
        umount -l "${mounted[$i]}" 2>/dev/null || true
    done
    mounted=()
}
trap umount_chroot EXIT

# never delete a tree that still has /dev or /proc bound inside it
nothing_mounted_under() {
    if [ -d "$1" ] && grep -q " ${1%/}/" /proc/mounts; then
        echo "refusing to clean $1: something is still mounted under it" >&2
        exit 1
    fi
}

in_root() {
    chroot "$root" /usr/bin/env -i HOME=/root TERM=dumb LANG=C.UTF-8 \
        DEBIAN_FRONTEND=noninteractive PATH=/usr/sbin:/usr/bin:/sbin:/bin "$@"
}

bootstrap() {
    say "Bootstrapping $SUITE"
    umount_chroot
    nothing_mounted_under "$root"
    rm -rf "${root:?}"
    mkdir -p "$root"
    local aptopt=()
    [ -n "$PROXY" ] && aptopt=(--aptopt="Acquire::http::Proxy \"$PROXY\"")
    mmdebstrap --mode=root --variant=minbase --keyring="$UBUNTU_KEYRING" \
        --components="main restricted universe multiverse" \
        --include=ca-certificates,ubuntu-keyring,systemd-sysv,apt-utils,gnupg \
        "${aptopt[@]}" \
        $SUITE "$root" "$MIRROR"
}

configure_apt() {
    say "Setting up apt in the image"
    rm -f "${root:?}/etc/apt/sources.list" "${root:?}"/etc/apt/sources.list.d/*
    install -m644 "$here/config/ubuntu.sources" "$root/etc/apt/sources.list.d/ubuntu.sources"
    # ubuntu.sources reads its servers from these; rift-system ships the
    # same files later, apt needs them now
    install -D -m644 "$here/packages/rift-base/release/apt/ubuntu-mirrors.list" \
        "$root/etc/apt/mirrors/ubuntu.list"
    install -D -m644 "$here/packages/rift-base/release/apt/ubuntu-security-mirrors.list" \
        "$root/etc/apt/mirrors/ubuntu-security.list"
    # what ubuntu.sources reads; rift-ubuntu-mirrors writes them again with
    # the country mirror first once the machine has a time zone. Until then
    # they are the lists above, in the same order.
    install -m644 "$root/etc/apt/mirrors/ubuntu.list" \
        "$root/etc/apt/mirrors/ubuntu-nearby.list"
    install -m644 "$root/etc/apt/mirrors/ubuntu-security.list" \
        "$root/etc/apt/mirrors/ubuntu-security-nearby.list"
    # the keyring and release packages bring their own sources and pins,
    # but they come from the Rift repo, so bootstrap that one by hand
    install -m644 "$here/packages/rift-base/keyring/rift-archive-keyring.gpg" \
        "$root/usr/share/keyrings/rift-archive-keyring.gpg"
    if [ "$LOCAL_REPO" = 1 ]; then
        mkdir -p "$root/var/cache/rift-local"
        cp "$WORK"/debs/*.deb "$WORK/debs/Packages" "$root/var/cache/rift-local/"
        echo "deb [trusted=yes] file:/var/cache/rift-local ./" \
            > "$root/etc/apt/sources.list.d/rift-local.list"
        # rift-archive-keyring brings the online Rift source; during the
        # build the packages come from the folder above only (the online
        # repo may not exist yet, or hold other builds of the same versions)
        mkdir -p "$root/etc/dpkg/dpkg.cfg.d"
        echo 'path-exclude=/etc/apt/sources.list.d/rift.sources' \
            > "$root/etc/dpkg/dpkg.cfg.d/99rift-build"
    else
        install -m644 "$here/packages/rift-base/release/apt/rift.sources" \
            "$root/etc/apt/sources.list.d/rift.sources"
    fi
    mkdir -p "$root/etc/apt/apt.conf.d"
    {
        echo 'APT::Install-Recommends "false";'
        echo 'Acquire::Languages "none";'
        if [ -n "$PROXY" ]; then
            echo "Acquire::http::Proxy \"$PROXY\";"
            # a host the cache must not stand in front of (PROXY_DIRECT=host)
            if [ -n "${PROXY_DIRECT:-}" ]; then
                echo "Acquire::http::Proxy::$PROXY_DIRECT \"DIRECT\";"
            fi
            # the cache only speaks http, https sources go straight out
            echo 'Acquire::https::Proxy "DIRECT";'
        fi
    } > "$root/etc/apt/apt.conf.d/99rift-build"
    in_root apt-get update -q
}

# Ubuntu can publish a kernel META-package before the kernel itself.
#
# Measured 2026-11-06, and it cost a 47-minute image build: resolute-updates
# offered linux-generic-hwe-26.04 = 7.0.0-43.43, whose
# linux-image-generic-hwe-26.04 requires linux-modules-7.0.0-43-generic -- a
# package absent from the WHOLE archive, while the complete 42.42 set sat in
# resolute-updates AND resolute-security. linux-meta is built and published
# separately from linux, so the two can be out of step for hours.
#
# apt 3.x does not fall back to the older meta. It picks the newest, finds
# the dependency unsatisfiable, and prints "Reached two conflicting assignments"
# followed by forty lines of unrelated `Depends: ... but it is not going to be
# installed` -- so the real cause, one missing package, is the last thing you
# find. That is why this says it in one line instead.
#
# The version is NOT written out here, and that is the whole point. The
# meta's NAME is read from what rift-system depends on, and the VERSION is the
# newest one apt can actually simulate installing. The day Ubuntu finishes
# publishing, the newest simulates clean, no pin is written, and this function
# does nothing -- the only acceptable shape for a workaround to someone else's
# archive, because a pinned version left behind would freeze every future image
# on an old kernel in silence.
KERNEL_PIN=etc/apt/preferences.d/99rift-build-kernel
pin_installable_kernel() {
    local meta versions v newest chosen=""
    meta=$(in_root apt-cache depends rift-system 2>/dev/null |
           awk '/Depends: linux-/ {print $2; exit}')
    if [ -z "$meta" ]; then
        echo "note: rift-system depends on no linux-* meta-package, nothing to pin"
        return 0
    fi
    versions=$(in_root apt-cache madison "$meta" 2>/dev/null | awk '{print $3}' | uniq)
    [ -n "$versions" ] || { echo "!! no version of $meta in the archive" >&2; return 1; }
    newest=$(printf '%s\n' "$versions" | head -1)
    # \u26a0\ufe0f Each version is PINNED and then simulated, never just named on the
    # command line. Measured: `apt-get install --simulate $meta=7.0.0-42.42`
    # fails even though that version is complete, because its dependency
    # linux-image-generic-hwe-26.04 (= 42.42) would be a DOWNGRADE from that
    # package's own candidate (43.43), and apt will not pick a non-candidate
    # version for a dependency on its own. With the pin in place first, the
    # same simulation passes. Probing without the pin reports every version as
    # broken and makes a working archive look unusable.
    for v in $versions; do
        write_kernel_pin "$meta" "$v"
        if in_root apt-get install -q --simulate "$meta" > /dev/null 2>&1; then
            chosen=$v; break
        fi
    done
    if [ -z "$chosen" ]; then
        rm -f "$root/$KERNEL_PIN"
        echo "!! no version of $meta can be installed at all: the archive is broken for this kernel, not Rift" >&2
        return 1
    fi
    if [ "$chosen" = "$newest" ]; then
        # the newest works: leave NOTHING behind
        rm -f "$root/$KERNEL_PIN"
        echo "ok: $meta $chosen is the newest and installs cleanly"
        return 0
    fi
    echo "!! $meta $newest is published but its kernel packages are NOT in the archive"
    echo "   pinning $chosen for this build only (removed from the image by clean_image)"
    write_kernel_pin "$meta" "$chosen"
}

# Pin-Priority 1001 on purpose: above 1000 is what allows a DOWNGRADE, which is
# exactly what choosing an older meta than the candidate is.
write_kernel_pin() {
    local meta=$1 version=$2
    mkdir -p "$root/etc/apt/preferences.d"
    cat > "$root/$KERNEL_PIN" <<EOF
# Build-time only: clean_image removes this file. $meta was published in a
# newer version than $version without the kernel binary packages it needs, and
# apt 3.x reports a conflict instead of falling back. See
# pin_installable_kernel in iso/build.sh.
Package: $meta ${meta/linux-generic/linux-image-generic} ${meta/linux-generic/linux-headers-generic}
Pin: version $version
Pin-Priority: 1001
EOF
}

# Rift rebuilds a few Ubuntu packages (plasma-workspace, plasma-desktop...) with
# its own patches, versioned "+rift". Two things break the image when Ubuntu
# publishes a newer point release of them, measured on 2026-11-18 (Plasma 6.6.7):
#  - the local build folder has no Release file, so the "o=Rift" pins of
#    rift-pins.pref cannot reach it, and Ubuntu's 6.6.7 beats Rift's 6.6.6;
#  - the other 6.6.7 packages (powerdevil...) need the 6.6.7 libraries, which
#    Rift's 6.6.6 does not provide.
# Same shape as the kernel pin: simulate first, pin only if it fails, and the
# file never ships (clean_image removes it). The real fix is to rebase the Rift
# patches on the new point release; this keeps the image consistent until then.
HOLD_PIN=etc/apt/preferences.d/99rift-build-hold
pin_rift_rebuilds() {
    local dump rift p v hold
    rm -f "$root/$HOLD_PIN"
    if in_root apt-get install -q --simulate "$@" > /dev/null 2>&1; then
        echo "ok: the package list installs without any build pin"
        return 0
    fi
    # every version of every package (apt-cache dumpavail shows the candidate
    # only, which hides the very Rift rebuilds this is about); the local
    # folder is read in place by apt, it is not copied to the lists
    dump=$(cat "$root"/var/lib/apt/lists/*_Packages "$root"/var/cache/rift-local/Packages 2>/dev/null || true)
    rift=$(awk '/^Package:/{p=$2} /^Version:/{if ($2 ~ /\+rift/) print p}' <<<"$dump" | sort -u)
    if [ -z "$rift" ]; then
        echo "!! the package list does not install, and no Rift rebuild is involved" >&2
        in_root apt-get install -q --simulate "$@" 2>&1 | tail -15 >&2
        return 1
    fi
    # Rift's version of each rebuilt package
    declare -A rv=()
    while read -r p v; do rv[$p]=$v; done < <(
        awk '/^Package:/{p=$2} /^Version:/{if ($2 ~ /\+rift/) print p, $2}' <<<"$dump" | sort -V)
    # Ubuntu versions of other packages that need a NEWER build of a rebuilt
    # package than Rift has (powerdevil 6.6.7 needs libkworkspace6-6 >= 6.6.7):
    # those are held, apt falls back to the version that fits. Holding the
    # whole point release is NOT possible: the archive keeps only the newest
    # update, and Rift's own packages were built against parts of it.
    hold=$(awk '/^Package:/{p=$2} /^Source:/{src=$2} /^Version:/{v=$2} /^(Pre-)?Depends:/{d=d","substr($0,index($0,":")+1)}
                /^$/{ if (v !~ /\+rift/) { n=split(d,a,/[,|]/); for(i=1;i<=n;i++) { x=a[i]; if (x !~ /\(>= /) continue
                    nm=x; sub(/^ +/,"",nm); sub(/[ (:].*/,"",nm); mv=x; sub(/.*\(>= */,"",mv); sub(/\).*/,"",mv); print (src ? src : p), v, nm, mv } } p=v=d=src="" }' <<<"$dump" |
        while read -r p v dep min; do
            [ -n "${rv[$dep]:-}" ] || continue
            if dpkg --compare-versions "$min" gt "${rv[$dep]}"; then echo "$p $v"; fi
        done | sort -u) || true
    # a held binary drags its whole source package at that version: powerdevil
    # 6.6.4 needs powerdevil-data (= 6.6.4), so 6.6.7 of the data must go too
    hold=$(awk 'NR==FNR {h[$1" "$2]=1; next}
                /^Package:/{p=$2} /^Source:/{src=$2} /^Version:/{v=$2}
                /^$/{ if (((src ? src : p)" "v) in h) print p, v; p=v=src="" }' \
               <(printf '%s\n' "$hold") - <<<"$dump" | sort -u) || true
    {
        echo "# Build-time only: clean_image removes this file. See pin_rift_rebuilds in iso/build.sh."
        echo "Package: ${!rv[*]}"
        echo "Pin: version /rift/"
        echo "Pin-Priority: 1001"
        while read -r p v; do
            [ -n "$p" ] || continue
            printf '\nPackage: %s\nPin: version %s\nPin-Priority: -1\n' "$p" "$v"
            echo "!! holding $p $v back for this build: it needs a newer Rift rebuild than the one built" >&2
        done <<<"$hold"
    } > "$root/$HOLD_PIN"
    if ! in_root apt-get install -q --simulate "$@" > /dev/null 2>&1; then
        echo "!! still not installable with the build pin:" >&2
        in_root apt-get install -q --simulate "$@" 2>&1 | tail -15 >&2
        return 1
    fi
    echo "ok: installable with the build pin ($HOLD_PIN, removed from the image)"
}

install_system() {
    say "Installing Rift"
    mount_chroot
    # no services starting inside the build
    printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d"
    chmod +x "$root/usr/sbin/policy-rc.d"

    # rift-release first: it brings the pins that keep snapd and friends out
    in_root apt-get install -y -q rift-release
    in_root apt-get update -q
    # before anything pulls the kernel in by dependency
    pin_installable_kernel
    local pkgs
    mapfile -t pkgs < <(grep -v '^\s*#' "$here/config/live.list" | grep -v '^\s*$')
    pin_rift_rebuilds "${pkgs[@]}"
    in_root apt-get install -y -q "${pkgs[@]}"
    in_root apt-get -y -q full-upgrade

    # Two Ubuntu resolute packages of the cybersecurity catalog unpack with
    # helper paths that do not match where their own commands look. Keep the
    # packaged files, only expose them at the path each command expects, and
    # only when the packaged pieces are actually there.
    #  - whatweb's /usr/bin/whatweb does require_relative 'lib/messages' while
    #    the helpers live directly in /usr/lib/ruby/vendor_ruby.
    #  - python3-impacket's /usr/share/impacket/script dispatches
    #    impacket-<name> to examples/<name>.py, but only five examples have
    #    /usr/bin symlinks; smbclient and GetUserSPNs are not among them.
    if [ -x "$root/usr/bin/whatweb" ] &&
       [ -f "$root/usr/lib/ruby/vendor_ruby/messages.rb" ] &&
       grep -q "require_relative 'lib/messages'" "$root/usr/bin/whatweb" &&
       [ ! -e "$root/usr/bin/lib" ] && [ ! -L "$root/usr/bin/lib" ]; then
        ln -s /usr/lib/ruby/vendor_ruby "$root/usr/bin/lib"
    fi
    if [ -x "$root/usr/share/impacket/script" ] &&
       [ -f "$root/usr/share/doc/python3-impacket/examples/smbclient.py" ] &&
       [ -f "$root/usr/share/doc/python3-impacket/examples/GetUserSPNs.py" ]; then
        install -d "$root/usr/local/bin"
        for cmd in impacket-smbclient impacket-GetUserSPNs; do
            if [ ! -e "$root/usr/local/bin/$cmd" ] && [ ! -L "$root/usr/local/bin/$cmd" ]; then
                ln -s /usr/share/impacket/script "$root/usr/local/bin/$cmd"
            fi
        done
    fi

    # the Rift kernel the installed system switches to: its packages travel
    # with the image (NVIDIA's modules for it too) so switching works
    # offline. The live session and the installer keep Ubuntu's signed
    # kernel, which starts with Secure Boot on without any key to enroll.
    if [ -n "${KERNEL_DEBS:-}" ]; then
        local deb
        install -d "$root/usr/share/rift/kernel/debs"
        for deb in "$KERNEL_DEBS"/linux-image-*-rift_*.deb "$KERNEL_DEBS"/linux-headers-*-rift_*.deb \
            "$KERNEL_DEBS"/linux-modules-nvidia-*-rift_*.deb; do
            case "$deb" in *-dbg_*|*\**) continue ;; esac
            install -m644 "$deb" "$root/usr/share/rift/kernel/debs/"
        done
    fi

    # old PCs: Setup puts grub-pc in on a PC started in BIOS mode, so GRUB
    # updates reach the start of its disk (installer rift-bios-grub). It
    # travels as files at the version of the GRUB already in the image: in
    # the image itself it would ask where to install GRUB on UEFI PCs too.
    local grub_version
    grub_version=$(in_root dpkg-query -W -f='${Version}' grub-pc-bin) ||
        die "grub-pc-bin is missing from the image: no BIOS install"
    install -d "$root/usr/share/rift/grub-pc"
    in_root sh -c "cd /usr/share/rift/grub-pc && apt-get download -q grub-pc=$grub_version grub-gfxpayload-lists" ||
        die "cannot fetch grub-pc $grub_version for BIOS installs"
    ls "$root"/usr/share/rift/grub-pc/grub-pc_*.deb "$root"/usr/share/rift/grub-pc/grub-gfxpayload-lists_*.deb >/dev/null ||
        die "grub-pc is not in the image: BIOS installs would never update GRUB"

    install -m644 "$here/config/casper.conf" "$root/etc/casper.conf"
    in_root locale-gen en_US.UTF-8 fr_CA.UTF-8 fr_FR.UTF-8 es_ES.UTF-8 de_DE.UTF-8 pt_BR.UTF-8 it_IT.UTF-8 >/dev/null
    printf 'LANG=en_US.UTF-8\n' > "$root/etc/default/locale"
    echo rift > "$root/etc/hostname"

    in_root update-initramfs -u -k all
    umount_chroot
}

check_image() {
    say "Checking the image"
    local bad=0 p
    for p in snapd apport whoopsie ubuntu-pro-client popularity-contest plasma-discover; do
        if in_root dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed'; then
            echo "!! $p is installed"; bad=1
        fi
    done
    grep -q '^ID=rift$' "$root/usr/lib/os-release" || { echo "!! os-release is not Rift's"; bad=1; }
    in_root dpkg-query -W -f='${Version}\n' firefox | grep -qv snap ||
        { echo "!! firefox is the snap wrapper"; bad=1; }
    for p in rsync netplan.io; do
        in_root dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' ||
            { echo "!! $p is missing"; bad=1; }
    done
    # The helper paths patched after install in install_system must be there
    # when their packages are in the image; every enabled cybersecurity
    # catalog tool is then reachable by the command its launcher runs.
    if in_root dpkg-query -W -f='${Status}' whatweb 2>/dev/null | grep -q 'ok installed'; then
        [ -L "$root/usr/bin/lib" ] ||
            { echo "!! whatweb helper path /usr/bin/lib is missing"; bad=1; }
    fi
    if in_root dpkg-query -W -f='${Status}' python3-impacket 2>/dev/null | grep -q 'ok installed'; then
        for cmd in impacket-smbclient impacket-GetUserSPNs; do
            [ -L "$root/usr/local/bin/$cmd" ] ||
                { echo "!! impacket command /usr/local/bin/$cmd is missing"; bad=1; }
        done
    fi
    [ -f "$root/etc/netplan/01-network-manager-all.yaml" ] ||
        { echo "!! no netplan config, wired networks would stay unmanaged"; bad=1; }

    # The first login. desktop_debs_needed() asks the SOURCE tree whether the
    # Rift desktop packages are needed; nothing until now asked the IMAGE whether
    # they actually arrived, and the two are not the same question.
    #
    # Measured on 2026-11-05: the image was built from plasma-desktop packages
    # dated 00:27, while the patch adding `Provides: rift-desktop-layout` was
    # committed at 21:12 -- and plasma-workspace, which carries the whole
    # layout-lookup fix, had never been built at all. The image came out looking
    # perfectly normal. An image whose packages came from the archive instead is
    # indistinguishable from a correct one until a new account signs in and finds
    # the upstream taskbar, or no taskbar at all.
    #
    # So each check reads the INSTALLED package and the INSTALLED file, never
    # the source tree or the .deb folder: those can be right while the image is
    # wrong, which is exactly what happened.
    local pkg version
    for pkg in plasma-workspace plasma-desktop-data; do
        version=$(in_root dpkg-query -W -f='${Version}' "$pkg" 2>/dev/null)
        case "$version" in
            *+rift*) ;;
            "") echo "!! $pkg is not installed in the image"; bad=1 ;;
            *) echo "!! $pkg in the image is $version, not a +rift build: this is the archive's package, so the Rift desktop patches are ABSENT from this image"; bad=1 ;;
        esac
    done
    # where libplasma reads a layout that belongs to the desktop itself
    [ -f "$root/usr/share/plasma/shells/org.kde.plasma.desktop/contents/layout.js" ] ||
        { echo "!! no layout.js in the shell package: a new account would start with no taskbar at all"; bad=1; }
    # and the look-and-feel must NOT carry one, or the shape of the bar travels
    # with the colour scheme again -- the defect the whole series undoes
    if ls -d "$root"/usr/share/plasma/look-and-feel/org.rift.*/contents/layouts >/dev/null 2>&1; then
        echo "!! a Rift look-and-feel ships layouts/ again: libplasma reads it FIRST, so switching look would hand the account somebody else's desktop"; bad=1
    fi

    # a French session: a package left out fails nothing, the words stay English
    bash "$here/tests/test_french_session.sh" --root "$root" || bad=1

    [ "$bad" = 0 ] && echo "ok: no snap, no reporters, Rift os-release, Firefox as a deb, Rift desktop packages installed with their layout"
    return "$bad"
}

clean_image() {
    say "Cleaning up"
    nothing_mounted_under "$root"
    # 99mmdebstrap holds the build proxy too, it must not ship
    rm -f "${root:?}/usr/sbin/policy-rc.d" "${root:?}/etc/apt/apt.conf.d/99rift-build" \
          "${root:?}/etc/apt/apt.conf.d/99mmdebstrap" "${root:?}/etc/apt/sources.list.d/rift-local.list"
    rm -rf "${root:?}/var/cache/rift-local"
    rm -f "${root:?}/etc/dpkg/dpkg.cfg.d/99rift-build"
    rm -f "${root:?}/$HOLD_PIN"
    # the build-time kernel pin must never ship: it would freeze the image on an
    # old kernel for ever, and nothing in the image would say why
    rm -f "${root:?}/$KERNEL_PIN"
    install -m644 "$here/packages/rift-base/release/apt/rift.sources" \
        "$root/etc/apt/sources.list.d/rift.sources"
    in_root apt-get clean
    rm -rf "${root:?}"/var/lib/apt/lists/* "${root:?}"/tmp/* "${root:?}"/var/tmp/* \
           "${root:?}"/var/cache/apt/*.bin "${root:?}"/root/.bash_history
    find "${root:?}/var/log" -type f -name '*.log' -delete
    if grep -rqi 'proxy' "$root/etc/apt/apt.conf.d/"; then
        echo "!! an apt proxy is left in the image:" >&2
        grep -rli 'proxy' "$root/etc/apt/apt.conf.d/" >&2
        exit 1
    fi
    : > "$root/etc/machine-id"
    rm -f "${root:?}/var/lib/dbus/machine-id"
    ln -sf ../run/systemd/resolve/stub-resolv.conf "$root/etc/resolv.conf"
}

# Hyprland, the other desktop Setup offers: not in the live system, a flat apt
# folder on the stick that the installer's riftdesktop job installs from, so
# picking it needs no network. Only what the live system lacks is fetched,
# which is what the installed system lacks too. About 5 MB.
gather_desktop_pool() {
    say "Gathering the Hyprland and KDE Plasma (standard) desktops for Setup"
    local pool=$WORK/desktops cache=/var/cache/rift-desktops
    rm -rf "$pool" "${root:?}$cache"
    mkdir -p "$pool" "$root$cache/partial"
    # /etc/resolv.conf of the image is resolved's stub link by now, and the
    # chroot's /run is an empty tmpfs: give it this machine's resolver there.
    # It goes away with the mounts and never reaches the image.
    mkdir -p "$root/run/systemd/resolve"
    cp -L /etc/resolv.conf "$root/run/systemd/resolve/stub-resolv.conf"
    in_root apt-get install -q -y --no-install-recommends --download-only \
        -o Dir::Cache::archives="$cache" rift-hyprland rift-plasma-standard
    mv "$root$cache"/*.deb "$pool/"
    rm -rf "${root:?}$cache"
    # Rift's own packages come from a file: source when LOCAL_REPO=1, and apt
    # uses such a package where it lies, never copying it to the cache
    if ! ls "$pool"/rift-hyprland_*.deb >/dev/null 2>&1; then
        cp "$WORK"/debs/rift-hyprland_*.deb "$pool/"
    fi
    if ! ls "$pool"/rift-plasma-standard_*.deb >/dev/null 2>&1; then
        cp "$WORK"/debs/rift-plasma-standard_*.deb "$pool/"
    fi
    # KDE's Dolphin for KDE Plasma (standard), from rift/desktop
    if ! ls "$pool"/rift-kde-dolphin_*.deb >/dev/null 2>&1; then
        cp "$WORK"/debs/rift-kde-dolphin_*.deb "$pool/"
    fi
    (cd "$pool" && dpkg-scanpackages --multiversion . /dev/null > Packages 2>/dev/null)
    grep -qx 'Package: rift-hyprland' "$pool/Packages" ||
        die "rift-hyprland is not in the desktop pool: Setup would offer a Hyprland it cannot install offline"
    grep -qx 'Package: rift-plasma-standard' "$pool/Packages" ||
        die "rift-plasma-standard is not in the desktop pool: Setup would offer a KDE Plasma it cannot install offline"
    grep -qx 'Package: rift-kde-dolphin' "$pool/Packages" ||
        die "rift-kde-dolphin is not in the desktop pool: KDE Plasma (standard) would install offline without its Dolphin"
    echo "ok: desktop pool, $(grep -c '^Package:' "$pool/Packages") packages, $(du -sh "$pool" | cut -f1)"
}

# --------------------------------------------------------------------- ISO

# Modules baked into the standalone UEFI GRUB: the plain-text menu and its
# commands, UEFI firmware setup, kernel loading with peimage (GRUB 2.14
# needs it to start a signed kernel under Secure Boot), the graphical theme
# and font stack, searching, and the filesystems the ISO and USB sticks use.
# memdisk + squash4 + gzio/xzio hold unicode.pf2 inside the signed image:
# Secure Boot lockdown forbids loading a font from the disc, and GRUB's font
# loader looks in (memdisk)/fonts/<name>.pf2 first for a bare name. Nothing
# is insmod'ed from a .mod file at boot, so Secure Boot lockdown never
# refuses a module.
grub_efi_modules=(
    normal configfile test echo true sleep reboot halt
    efifwsetup linux peimage boot mmap relocator
    video font gfxterm gfxmenu png jpeg efi_gop all_video video_fb
    bitmap bitmap_scale minicmd regexp gettext terminfo
    search search_fs_file search_fs_uuid search_label
    memdisk squash4 gzio xzio
    iso9660 fat ext2 exfat ntfs udf part_gpt part_msdos
)

# The ISO's own MOK: one reusable RSA-2048 keypair signs the standalone
# UEFI GRUB and the live kernel. Its certificate travels on the ISO and on
# the ESP root as MOK.der so each PC enrolls it once through MokManager;
# later images from this build machine keep using the same key.
#
# Refuses a partial set and never overwrites existing files. A complete set
# is validated before use (key matches certificate, DER matches PEM,
# RSA-2048, CA:FALSE, digitalSignature, codeSigning only, no module-signing
# EKU 1.3.6.1.4.1.2312.16.1.2, not expired).
ensure_mok() {
    local dir=${MOK_DIR:-/root/rift-secrets}
    local priv=$dir/MOK.priv cert=$dir/MOK.pem der=$dir/MOK.der
    local have=0 f present=() missing=()
    for f in "$priv" "$cert" "$der"; do
        if [ -e "$f" ] || [ -L "$f" ]; then
            have=$((have + 1))
            present+=("${f##*/}")
        else
            missing+=("${f##*/}")
        fi
    done

    if [ "$have" != 0 ] && [ "$have" != 3 ]; then
        die "incomplete MOK key set in $dir: found ${present[*]}; missing ${missing[*]} (refusing to overwrite or replace it)"
    fi

    if [ "$have" = 0 ]; then
        local tmp
        if [ ! -d "$dir" ]; then
            mkdir -p -m 700 "$dir" || die "cannot create MOK directory $dir"
            chmod 700 "$dir" 2>/dev/null || true
        fi
        tmp=$(mktemp -d "$dir/.MOK.XXXXXX") ||
            die "cannot create a temporary MOK directory in $dir"
        if ! (
            cat > "$tmp/mok.cnf" <<'EOF'
[req]
distinguished_name = dn
x509_extensions = v3
prompt = no

[dn]
O = Rift OS
CN = Rift OS ISO Secure Boot MOK

[v3]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = codeSigning
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
EOF
            openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 \
                -out "$tmp/MOK.priv" >/dev/null 2>&1 &&
            openssl req -new -x509 -key "$tmp/MOK.priv" \
                -out "$tmp/MOK.pem" -days 3650 -sha256 \
                -config "$tmp/mok.cnf" >/dev/null 2>&1 &&
            openssl x509 -in "$tmp/MOK.pem" -outform DER \
                -out "$tmp/MOK.der" >/dev/null 2>&1
        ); then
            rm -rf "$tmp"
            die "could not generate the ISO MOK keypair in $dir (openssl failed)"
        fi
        chmod 600 "$tmp/MOK.priv"
        chmod 644 "$tmp/MOK.pem" "$tmp/MOK.der"
        mv -f "$tmp/MOK.priv" "$priv"
        mv -f "$tmp/MOK.pem" "$cert"
        mv -f "$tmp/MOK.der" "$der"
        rm -rf "$tmp"
        say "Generated the ISO MOK keypair in $dir (reused by later builds)"
    else
        say "Reusing the ISO MOK keypair in $dir"
    fi

    local key_pub cert_pub text ext
    key_pub=$(openssl pkey -in "$priv" -pubout 2>/dev/null) ||
        die "MOK.priv in $dir is not a usable private key (refusing to overwrite)"
    cert_pub=$(openssl x509 -in "$cert" -noout -pubkey 2>/dev/null) ||
        die "MOK.pem in $dir is not a valid certificate (refusing to overwrite)"
    [ "$key_pub" = "$cert_pub" ] ||
        die "MOK.priv and MOK.pem in $dir do not match (refusing to overwrite)"
    openssl x509 -in "$cert" -checkend 0 -noout >/dev/null 2>&1 ||
        die "MOK.pem in $dir is expired (refusing to overwrite)"
    openssl x509 -inform DER -in "$der" -noout >/dev/null 2>&1 ||
        die "MOK.der in $dir is not a valid DER certificate (refusing to overwrite)"
    openssl x509 -in "$cert" -outform DER 2>/dev/null | cmp -s - "$der" ||
        die "MOK.der in $dir does not match MOK.pem (refusing to overwrite)"
    text=$(openssl x509 -in "$cert" -noout -text 2>/dev/null) ||
        die "MOK.pem in $dir cannot be read (refusing to overwrite)"
    if ! grep -q 'Public Key Algorithm: rsaEncryption' <<<"$text" ||
       ! grep -q 'Public-Key: (2048 bit)' <<<"$text"; then
        die "MOK.pem in $dir is not an RSA-2048 certificate (refusing to overwrite)"
    fi
    ext=$(openssl x509 -in "$cert" -noout -ext basicConstraints 2>/dev/null) || ext=
    grep -q 'CA:FALSE' <<<"$ext" ||
        die "MOK.pem in $dir is not CA:FALSE (refusing to overwrite)"
    ext=$(openssl x509 -in "$cert" -noout -ext keyUsage 2>/dev/null) || ext=
    grep -q 'Digital Signature' <<<"$ext" ||
        die "MOK.pem in $dir lacks the digitalSignature key usage (refusing to overwrite)"
    ext=$(openssl x509 -in "$cert" -noout -ext extendedKeyUsage 2>/dev/null) || ext=
    grep -q 'Code Signing' <<<"$ext" ||
        die "MOK.pem in $dir lacks the codeSigning extended key usage (refusing to overwrite)"
    if grep -q '1\.3\.6\.1\.4\.1\.2312\.16\.1\.2' <<<"$text"; then
        die "MOK.pem in $dir carries the module-signing-only EKU 1.3.6.1.4.1.2312.16.1.2; a MOK must not (refusing to overwrite)"
    fi
    ext=$(openssl x509 -in "$cert" -noout -ext subjectKeyIdentifier 2>/dev/null) || ext=
    [ -n "$ext" ] ||
        die "MOK.pem in $dir lacks a subject key identifier (refusing to overwrite)"
    chmod 600 "$priv"
    chmod 644 "$cert" "$der"
}

make_iso() {
    say "Laying out the ISO"
    umount_chroot

    # Check the host Secure Boot tools and the reusable MOK before the slow
    # squashfs step, so a missing shim or key fails early.
    command -v openssl >/dev/null ||
        die "openssl is missing on the build host (apt install openssl)"
    command -v sbsign >/dev/null ||
        die "sbsign is missing on the build host (apt install sbsigntool)"
    command -v sbverify >/dev/null ||
        die "sbverify is missing on the build host (apt install sbsigntool)"
    local host_shim=/usr/lib/shim/shimx64.efi.signed
    local host_mmx64=/usr/lib/shim/mmx64.efi
    [ -f "$host_shim" ] ||
        die "the Microsoft-signed shim is missing: $host_shim (apt install shim-signed)"
    [ -f "$host_mmx64" ] ||
        die "MOK Manager is missing: $host_mmx64 (apt install shim-signed)"
    local grub_modules_dir=$root/usr/lib/grub/x86_64-efi
    [ -d "$grub_modules_dir" ] ||
        die "grub-efi-amd64-bin is missing from the image: no UEFI GRUB modules"
    [ -f "$root/usr/share/grub/unicode.pf2" ] ||
        die "unicode.pf2 is missing from the image: GRUB cannot draw its menu under Secure Boot"
    local m
    for m in "${grub_efi_modules[@]}"; do
        [ -f "$grub_modules_dir/$m.mod" ] ||
            die "the image's GRUB has no $m.mod ($grub_modules_dir): grub-efi-amd64-bin is incomplete"
    done
    local grub_ver grub_upstream
    grub_ver=$(in_root dpkg-query -W -f='${Version}' grub-efi-amd64-bin 2>/dev/null) ||
        die "grub-efi-amd64-bin is missing from the image: no UEFI GRUB"
    grub_upstream=${grub_ver%%-*}
    ensure_mok
    local mok_priv=$MOK_DIR/MOK.priv mok_cert=$MOK_DIR/MOK.pem mok_der=$MOK_DIR/MOK.der

    rm -rf "${iso:?}"
    mkdir -p "$iso"/{casper,.disk,boot/grub/fonts,boot/grub/themes,EFI/BOOT}

    local kver
    kver=$(find "$root/boot" -maxdepth 1 -name 'vmlinuz-*' -printf '%f\n' | sed 's/^vmlinuz-//' | sort -V | tail -1)
    cp "$root/boot/vmlinuz-$kver" "$iso/casper/vmlinuz"
    # Add the MOK signature beside Canonical's (sbsign keeps both): shim's
    # MOK lets GRUB's lockdown loader start it with Secure Boot on.
    sbsign --key "$mok_priv" --cert "$mok_cert" \
        --output "$iso/casper/vmlinuz.signed" "$iso/casper/vmlinuz" ||
        die "sbsign could not add the MOK signature to casper/vmlinuz"
    mv "$iso/casper/vmlinuz.signed" "$iso/casper/vmlinuz"
    sbverify --cert "$mok_cert" "$iso/casper/vmlinuz" ||
        die "signed casper/vmlinuz does not verify with $mok_cert"
    cp "$root/boot/initrd.img-$kver" "$iso/casper/initrd"

    in_root dpkg-query -W --showformat='${Package} ${Version}\n' > "$iso/casper/filesystem.manifest"
    grep -E '^(casper|calamares|calamares-settings-rift|libcalamares[^ ]*|calamares-data) ' \
        "$iso/casper/filesystem.manifest" | cut -d' ' -f1 > "$iso/casper/filesystem.manifest-remove"
    du -sx --block-size=1 "$root" | cut -f1 > "$iso/casper/filesystem.size"

    if [ -f "$WORK/desktops/Packages" ]; then
        mkdir -p "$iso/rift"
        cp -r "$WORK/desktops" "$iso/rift/desktops"
    fi

    say "Packing the squashfs (this is the slow part)"
    # SQUASHFS_COMP: zstd 22 by default; xz is 5 % smaller but the live
    # system reads it so slowly that it takes minutes to reach the desktop
    # SQUASHFS_PROCS: the thread count stays a setting
    # shellcheck disable=SC2086
    mksquashfs "$root" "$iso/casper/filesystem.squashfs" \
        ${SQUASHFS_COMP:--comp zstd -Xcompression-level 22 -b 1M} \
        -noappend -quiet -mem 1G -processors "${SQUASHFS_PROCS:-3}"

    echo "Rift OS $version - amd64 ($stamp)" > "$iso/.disk/info"
    touch "$iso/.disk/base_installable"
    echo "full_cd/single" > "$iso/.disk/cd_type"
    # Read back by grub.cfg: placed after every other file (--sort-weight -1
    # below), it reads back only from a copy that reached the end of the
    # image. A Ventoy copy that never finished otherwise fails on GRUB's
    # "invalid magic number" (tests/test_damaged_copy.sh).
    echo 'set rift_complete=1' > "$iso/.disk/rift-complete"

    # Secure Boot chain: Microsoft-signed shim -> our MOK-signed standalone
    # UEFI GRUB (all modules baked in) -> MOK-signed kernel. MokManager and
    # MOK.der sit next to the shim so a PC enrolls the reusable MOK once.
    cp -L "$host_shim" "$iso/EFI/BOOT/BOOTX64.EFI"
    cp "$host_mmx64" "$iso/EFI/BOOT/mmx64.efi"
    local shim_sigs
    shim_sigs=$(sbverify --list "$iso/EFI/BOOT/BOOTX64.EFI" 2>/dev/null) ||
        die "sbverify cannot read the signature on EFI/BOOT/BOOTX64.EFI"
    if ! grep -q 'Microsoft Corporation UEFI CA 2011' <<<"$shim_sigs" ||
       ! grep -q 'Microsoft Windows UEFI Driver Publisher' <<<"$shim_sigs"; then
        die "EFI/BOOT/BOOTX64.EFI is not the Microsoft-signed shim"
    fi

    # Standalone UEFI GRUB from the image's own modules + embedded SBAT,
    # then signed with the MOK (not a prebuilt signed package image). The
    # Ubuntu rows mirror the image's grub-efi-amd64-bin package, so a later
    # shim revocation of this Ubuntu GRUB applies to this image too.
    #
    # Secure Boot lockdown forbids GRUB to read a font from the disc
    # ("prohibited by secure boot policy"), so bundle unicode.pf2 in a
    # squashfs memdisk inside the signed image. GRUB's font loader tries
    # (memdisk)/fonts/<name>.pf2 first for a bare name ("loadfont unicode").
    rm -rf "${root:?}/tmp/rift-memdisk" "$root/tmp/rift-memdisk.squashfs"
    mkdir -p "$root/tmp/rift-memdisk/fonts"
    cp "$root/usr/share/grub/unicode.pf2" "$root/tmp/rift-memdisk/fonts/unicode.pf2"
    if ! mksquashfs "$root/tmp/rift-memdisk" "$root/tmp/rift-memdisk.squashfs" \
            -noappend -comp xz -all-root >/dev/null; then
        rm -rf "$root/tmp/rift-memdisk" "$root/tmp/rift-memdisk.squashfs"
        die "mksquashfs failed to build the UEFI GRUB font memdisk"
    fi
    cat > "$root/tmp/rift-sbat.csv" <<EOF
sbat,1,SBAT Version,sbat,1,https://github.com/rhboot/shim/blob/main/SBAT.md
grub,5,Free Software Foundation,grub,$grub_upstream,https://www.gnu.org/software/grub/
grub.ubuntu,2,Ubuntu,grub2,$grub_ver,https://www.ubuntu.com/
grub.ubuntu26,1,Ubuntu,grub2,$grub_ver,https://www.ubuntu.com/
grub.peimage,2,Canonical,grub2,$grub_ver,https://salsa.debian.org/grub-team/grub/-/blob/master/debian/patches/secure-boot/efi-use-peimage-shim.patch
grub.rift,1,Rift OS,grub2,$grub_ver,https://rift.example/
EOF
    if ! chroot "$root" grub-mkimage -O x86_64-efi -d /usr/lib/grub/x86_64-efi \
            -m /tmp/rift-memdisk.squashfs \
            -p /boot/grub -s /tmp/rift-sbat.csv -o /tmp/rift-grubx64.efi \
            "${grub_efi_modules[@]}"; then
        rm -rf "$root/tmp/rift-sbat.csv" "$root/tmp/rift-grubx64.efi" \
            "$root/tmp/rift-memdisk" "$root/tmp/rift-memdisk.squashfs"
        die "grub-mkimage failed to build the standalone UEFI GRUB image"
    fi
    rm -rf "$root/tmp/rift-sbat.csv" "$root/tmp/rift-memdisk" \
        "$root/tmp/rift-memdisk.squashfs"
    sbsign --key "$mok_priv" --cert "$mok_cert" \
        --output "$iso/EFI/BOOT/grubx64.efi" "$root/tmp/rift-grubx64.efi" ||
        die "sbsign could not sign the standalone UEFI GRUB image"
    rm -f "$root/tmp/rift-grubx64.efi"
    sbverify --cert "$mok_cert" "$iso/EFI/BOOT/grubx64.efi" ||
        die "the signed UEFI GRUB image does not verify with $mok_cert"
    # Every module must be inside the signed image: Secure Boot lockdown
    # refuses insmod from a .mod file, and peimage is what lets GRUB 2.14
    # start a signed kernel at all ("error: cannot load image" without it).
    if ! python3 - "$iso/EFI/BOOT/grubx64.efi" "${grub_efi_modules[@]}" <<'PY'
import struct, sys

data = open(sys.argv[1], 'rb').read()
names = set()
at = data.find(b'\x7fELF\x02\x01')
while at >= 0:
    try:
        shoff = struct.unpack_from('<Q', data, at + 0x28)[0]
        size, count, strndx = struct.unpack_from('<HHH', data, at + 0x3a)
        def sec(k):
            return struct.unpack_from('<IIQQQQIIQQ', data, at + shoff + k * size)
        if strndx < count:
            strtab = sec(strndx)[4]
            for k in range(count):
                s = sec(k)
                if data[at + strtab + s[0]:].split(b'\0', 1)[0] == b'.modname':
                    names.add(data[at + s[4]:at + s[4] + s[5]].split(b'\0', 1)[0].decode())
    except (struct.error, UnicodeDecodeError):
        pass
    at = data.find(b'\x7fELF\x02\x01', at + 4)
missing = [m for m in sys.argv[2:] if m not in names]
if missing:
    sys.exit("missing embedded GRUB modules: " + " ".join(missing))
if len(names) < len(sys.argv) - 2:
    sys.exit("too few embedded GRUB modules: %d" % len(names))
PY
    then
        die "the signed UEFI GRUB image is missing a baked-in module"
    fi
    if ! grep -a -q 'sbat,1,SBAT Version,sbat,1,https://github.com/rhboot/shim/blob/main/SBAT.md' "$iso/EFI/BOOT/grubx64.efi" ||
       ! grep -a -q "grub.ubuntu,2,Ubuntu,grub2,$grub_ver," "$iso/EFI/BOOT/grubx64.efi" ||
       ! grep -a -q 'grub.rift,1,Rift OS,grub2,' "$iso/EFI/BOOT/grubx64.efi"; then
        die "the signed UEFI GRUB image lacks its SBAT metadata"
    fi
    # The font must actually be inside the signed image (squashfs memdisk
    # with fonts/unicode.pf2), not only on the disc where Secure Boot
    # refuses to load it.
    if ! python3 - "$iso/EFI/BOOT/grubx64.efi" <<'PY'
import struct, sys

data = open(sys.argv[1], 'rb').read()
at = data.find(b'hsqs')
while at >= 0:
    if at + 32 <= len(data):
        inodes = struct.unpack_from('<I', data, at + 4)[0]
        major = struct.unpack_from('<H', data, at + 28)[0]
        if major == 4 and 2 <= inodes <= 100:
            sys.exit(0)
    at = data.find(b'hsqs', at + 4)
sys.exit("no embedded squashfs font memdisk")
PY
    then
        die "the signed UEFI GRUB image has no baked-in unicode.pf2 font memdisk"
    fi

    # MOK.der at the ISO root (and on the ESP in the FAT image below):
    # MokManager offers it from either filesystem on first boot.
    cp "$mok_der" "$iso/MOK.der"
    cp "$here/boot/grub/grub.cfg" "$iso/boot/grub/grub.cfg"
    if [ -f "$root/usr/share/grub/unicode.pf2" ]; then
        cp "$root/usr/share/grub/unicode.pf2" "$iso/boot/grub/fonts/"
    fi
    # the menu's look: theme and its text pictures from here, background,
    # eye and highlight from grub-theme-rift so it matches the installed one
    local theme=$iso/boot/grub/themes/rift f
    cp -r "$here/boot/grub/themes/rift" "$iso/boot/grub/themes/"
    for f in background.png logo.png select_c.png select_e.png select_w.png; do
        cp "$root/usr/share/grub/themes/rift/$f" "$theme/"
    done

    # BIOS boot for old PCs, laid out like Ubuntu's own image: GRUB's El
    # Torito image, its modules (grub.cfg loads vbe there), and the hybrid
    # MBR so a USB stick starts in BIOS mode too. grub-pc-bin comes with
    # rift-system; without it the image would quietly be UEFI-only.
    local bios=$root/usr/lib/grub/i386-pc
    [ -f "$bios/boot_hybrid.img" ] || die "grub-pc-bin is missing from the image: no BIOS boot"
    mkdir -p "$iso/boot/grub/i386-pc"
    cp "$bios"/*.mod "$bios"/*.lst "$iso/boot/grub/i386-pc/"
    chroot "$root" grub-mkimage -O i386-pc-eltorito -d /usr/lib/grub/i386-pc -p /boot/grub \
        -o /tmp/rift-eltorito.img biosdisk iso9660 part_msdos part_gpt search \
        normal configfile linux echo test font gfxterm vbe all_video sleep reboot
    mv "$root/tmp/rift-eltorito.img" "$iso/boot/grub/i386-pc/eltorito.img"

    # A stick written with a tool that changed it fails this check, from
    # the "Check the USB stick for errors" entry (casper integrity-check)
    (cd "$iso" && find . -type f ! -name md5sum.txt -print0 | sort -z | xargs -0 md5sum > md5sum.txt)

    # FAT image with the same EFI files, used as the El Torito EFI boot
    # image and as the ESP when the ISO is written to a USB stick
    local efi=$WORK/efi.img
    rm -f "${efi:?}"
    # The signed GRUB now carries the unicode.pf2 font memdisk (~0.8 MB
    # compressed), so the ESP needs more than the old 4 MB to hold shim,
    # MokManager, GRUB, MOK.der and grub.cfg together.
    mkfs.vfat -C -n RIFT_EFI "$efi" 12288 >/dev/null
    mmd -i "$efi" ::/EFI ::/EFI/BOOT ::/boot ::/boot/grub ::/.disk
    mcopy -i "$efi" "$iso"/EFI/BOOT/* ::/EFI/BOOT/
    mcopy -i "$efi" "$iso/MOK.der" ::/MOK.der
    mcopy -i "$efi" "$iso/boot/grub/grub.cfg" ::/boot/grub/
    mcopy -i "$efi" "$iso/.disk/info" ::/.disk/info

    say "Writing $name.iso"
    mkdir -p "$OUT"
    xorriso -as mkisofs -r -J -joliet-long -iso-level 3 \
        -V "$volume" -o "$OUT/$name.iso" \
        --grub2-mbr "$bios/boot_hybrid.img" -partition_offset 16 --mbr-force-bootable \
        -append_partition 2 0xef "$efi" -appended_part_as_gpt \
        -iso_mbr_part_type a2a0d0eb-e5b9-3344-87c0-68b6b72699c7 \
        -c /boot.catalog \
        -b /boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
        -eltorito-alt-boot \
        -e --interval:appended_partition_2:all:: -no-emul-boot \
        --sort-weight -1 /.disk/rift-complete \
        "$iso"

    (cd "$OUT" && sha256sum "$name.iso" > "$name.iso.sha256")
    # [ -d ] first: gpg would create an empty keyring where there is none
    if [ -d "$GPG_HOME" ] &&
            GNUPGHOME=$GPG_HOME gpg --batch --list-secret-keys "$GPG_KEY" >/dev/null 2>&1; then
        GNUPGHOME=$GPG_HOME gpg --batch --yes --local-user "$GPG_KEY!" \
            --armor --detach-sign "$OUT/$name.iso.sha256"
    else
        echo "no archive key here: $name.iso.sha256 is not signed (tools/release-files signs the release)"
    fi
    ls -lh "$OUT/$name.iso"
}

# -------------------------------------------------------------------- main

# Sourced by tests/test_secure_boot.sh to exercise ensure_mok(); executed
# directly for a build.
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    [ "$(id -u)" = 0 ] || { echo "run me as root" >&2; exit 1; }
    mkdir -p "$WORK"

    case "${1:-all}" in
        packages) build_packages ;;
        all)
            build_packages
            bootstrap
            configure_apt
            install_system
            mount_chroot; check_image; gather_desktop_pool; umount_chroot
            clean_image
            make_iso
            ;;
        iso) make_iso ;;
        compiled)
            # only build the compiled packages, to try them out; nothing is published
            mkdir -p "$WORK/debs-compiled"
            for dir in $(compiled_sources); do
                build_compiled "$dir" "$WORK/debs-compiled"
            done
            ls -1 "$WORK/debs-compiled"
            ;;
        *) echo "usage: $0 [all|packages|iso|compiled]" >&2; exit 2 ;;
    esac
fi
