#!/bin/bash
# rift-gaming depends on rift-proton, which is built apart (GE-Proton):
# the image build has to take it in, like rift-wine.
#   tests/test_proton_in_image.sh
here=$(cd "$(dirname "$0")/.." && pwd)
bad=0
fail() { echo "FAIL: $*"; bad=1; }
deps=$(awk '/^Package: rift-gaming/{p=1} p&&/^$/{exit} p' "$here/packages/rift-base/debian/control")
if grep -q 'rift-proton' <<<"$deps"; then
    grep -q '^ *add_proton_debs "\$debs"' "$here/build.sh" || fail "rift-gaming needs rift-proton, build.sh never adds it"
    grep -q 'PROTON_DEBS' "$here/build.sh" || fail "build.sh has no PROTON_DEBS"
fi
[ "$bad" = 0 ] && echo "ok: rift-proton goes into the image"
exit "$bad"
