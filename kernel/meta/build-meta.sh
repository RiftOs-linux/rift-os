#!/bin/sh
# Builds the archive packages that always point at the newest Rift kernel,
# the way Ubuntu's linux-generic does for its own:
#
#   linux-rift                          image and headers
#   linux-image-rift                    linux-image-<release>
#   linux-headers-rift                  linux-headers-<release>
#   linux-modules-nvidia-<branch>-rift  NVIDIA's <branch> modules for it
#   linux-modules-<name>-rift           an out-of-tree driver for it
#                                       (oot/build-oot-module.sh)
#
# A kernel update is a new build of these: apt sees new dependencies and
# installs the new kernel next to the one in use (each build has a release
# of its own), which stays as the fallback.
#
# The NVIDIA one stands in for nvidia-dkms-<branch>, which NVIDIA's driver
# depends on: without it apt would install DKMS, which builds the modules
# on the computer and signs them with a key made there (Easy Anti-Cheat
# Linux v2 refuses any enrolled key it does not know). It also holds back
# a newer driver from Ubuntu until Rift has built the modules for it.
#
#   meta/build-meta.sh <out> <linux-image-<rel>.deb> <linux-headers-<rel>.deb> \
#       [linux-modules-nvidia-<branch>-<rel>.deb | linux-modules-<name>-<rel>.deb ...]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=${1:?"usage: build-meta.sh <out> <image.deb> <headers.deb> [nvidia modules .deb ...]"}
image=${2:?"linux-image-<release>.deb"}
headers=${3:?"linux-headers-<release>.deb"}
shift 3

die() { echo "build-meta.sh: $*" >&2; exit 1; }

ipkg=$(dpkg-deb -f "$image" Package)
case $ipkg in linux-image-*-rift) ;; *) die "$image is not a Rift kernel ($ipkg)" ;; esac
rel=${ipkg#linux-image-}
kver=$(dpkg-deb -f "$image" Version)
[ "$(dpkg-deb -f "$headers" Package)" = "linux-headers-$rel" ] ||
    die "$headers is not the headers of $rel"
[ "$(dpkg-deb -f "$headers" Version)" = "$kver" ] || die "$headers is not version $kver"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$out"

# meta <package> <version> <depends> <description> [extra control lines]
meta() {
    p=$1 v=$2 d=$3 desc=$4 extra=${5:-}
    root=$work/$p
    mkdir -p "$root/DEBIAN" "$root/usr/share/doc/$p"
    {
        echo "Package: $p"
        echo "Version: $v"
        echo "Architecture: amd64"
        echo "Section: kernel"
        echo "Priority: optional"
        echo "Maintainer: Rift OS <contact@rift.example>"
        echo "Depends: $d"
        [ -n "$extra" ] && printf '%s\n' "$extra"
        echo "Description: $desc"
        echo " This package depends on the newest Rift kernel build, so that"
        echo " updates bring each new Rift kernel in next to the one in use."
    } > "$root/DEBIAN/control"
    printf 'Rift OS metapackage. See /usr/share/doc/linux-rift.\n' > "$root/usr/share/doc/$p/README"
    # One package owns the GRUB setting even with several images installed.
    if [ "$p" = linux-image-rift ]; then
        cfg=/etc/default/grub.d/63-rift-crash-lang.cfg
        install -D -m 644 "$here/63-rift-crash-lang.cfg" "$root$cfg"
        printf '%s\n' "$cfg" > "$root/DEBIAN/conffiles"
        cat > "$root/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v update-grub >/dev/null 2>&1; then
    update-grub
fi
EOF
        chmod 755 "$root/DEBIAN/postinst"
    fi
    dpkg-deb --root-owner-group -b "$root" "$out/${p}_${v}_amd64.deb" >/dev/null
    echo "$out/${p}_${v}_amd64.deb"
}

meta linux-image-rift "$kver" "linux-image-$rel (= $kver)" "Rift kernel (newest image)"
meta linux-headers-rift "$kver" "linux-headers-$rel (= $kver)" "Rift kernel (newest headers)"
meta linux-rift "$kver" "linux-image-rift (= $kver), linux-headers-rift (= $kver)" \
    "Rift kernel (image and headers)"

for nv in "$@"; do
    npkg=$(dpkg-deb -f "$nv" Package)
    case $npkg in
        linux-modules-nvidia-*-"$rel") branch=${npkg#linux-modules-nvidia-}; branch=${branch%-"$rel"} ;;
        linux-modules-*-"$rel")
            # an out-of-tree driver: its metapackage follows the newest
            # kernel and stands in for the DKMS source it was built from
            name=${npkg#linux-modules-}; name=${name%-"$rel"}
            opkgver=$(dpkg-deb -f "$nv" Version)       # 6.30.223.271-29ubuntu1+rift1
            over=${opkgver%+rift*}
            provides=$(dpkg-deb -f "$nv" Provides)
            [ -n "$provides" ] || die "$nv provides no DKMS source"
            meta "linux-modules-$name-rift" "$kver+${over%%-*}" "$npkg (= $opkgver)" \
                "$name kernel modules for the newest Rift kernel" "Provides: $provides"
            continue ;;
        *) die "$nv is not kernel modules for $rel ($npkg)" ;;
    esac
    nvpkgver=$(dpkg-deb -f "$nv" Version)          # 580.178.04-0ubuntu0.26.04.1+rift1
    nvver=${nvpkgver%+rift*}                         # the driver version it was built from
    upstream=${nvver%%-*}                            # 580.178.04
    major=${upstream%%.*}                            # 580
    meta "linux-modules-nvidia-$branch-rift" "$kver+nv$upstream" \
        "$npkg (= $nvpkgver), nvidia-kernel-common-$major (>= $upstream)" \
        "NVIDIA $branch kernel modules for the newest Rift kernel" \
        "Provides: nvidia-dkms-$branch (= $nvver), nvidia-prebuilt-kernel
Breaks: nvidia-kernel-common-$major (>= $upstream+1~)"
done
