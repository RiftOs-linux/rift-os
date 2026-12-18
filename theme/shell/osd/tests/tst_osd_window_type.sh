#!/bin/sh
# The OSD must reach KWin as an on-screen display, so it shows above
# fullscreen games. Measured on Rift 1.0.12 (Plasma 6, Wayland): a
# PlasmaCore.Dialog of type OnScreenDisplay that also assigns `flags`
# loses its role (KWin layer 3, under a fullscreen window); without the
# assignment it is an OSD (layer 8, above it).
#   tst_osd_window_type.sh <osd directory>
set -eu
osd="$1/Osd.qml"
code=$(grep -v '^[[:space:]]*//' "$osd")
fail=0
printf '%s\n' "$code" | grep -q 'type: PlasmaCore.Dialog.OnScreenDisplay' \
    || { echo "FAIL: Osd.qml is not an OnScreenDisplay dialog"; fail=1; }
if printf '%s\n' "$code" | grep -qE '^[[:space:]]*flags:'; then
    echo "FAIL: Osd.qml assigns flags, which drops the OnScreenDisplay role"; fail=1
fi
[ "$fail" -eq 0 ] && echo "ok: the OSD keeps its OnScreenDisplay role"
exit "$fail"
