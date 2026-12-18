#!/bin/sh
# Turns the <package>.modaliases files of oot/build-oot-module.sh into
# rift-base's driver index (release/drivers/rift-modules.index): one line
# per device pattern,
#
#   <modalias pattern> TAB <metapackage> TAB <module>
#
# the metapackage being linux-modules-<name>-rift, which meta/build-meta.sh
# builds and which follows the newest Rift kernel. rift-hw-drivers reads
# it to install the driver of a device the kernel tree has none for.
#
#   oot/make-index.sh <folder with *.modaliases> > rift-modules.index
set -eu
dir=${1:?"usage: make-index.sh <folder with *.modaliases>"}
echo "# Rift OS: devices whose driver is a Rift-built out-of-tree module."
echo "# Made by kernel/oot/make-index.sh; do not edit by hand."
found=
for f in "$dir"/linux-modules-*-rift.modaliases; do
    [ -e "$f" ] || continue
    pkg=${f##*/}; pkg=${pkg%.modaliases}
    # linux-modules-<name>-<x.y.z>-<abi>-rift -> linux-modules-<name>-rift
    meta=$(printf '%s\n' "$pkg" | sed -E 's/-[0-9]+\.[0-9]+\.[0-9]+-[^-]+-rift$/-rift/')
    [ "$meta" != "$pkg" ] || { echo "make-index.sh: $pkg is not named after a Rift kernel" >&2; exit 1; }
    awk -F '\t' -v m="$meta" 'NF == 2 && $1 != "" { print $1 "\t" m "\t" $2 }' "$f"
    found=yes
done | sort -u
