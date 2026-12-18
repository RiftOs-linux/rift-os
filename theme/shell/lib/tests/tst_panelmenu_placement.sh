#!/bin/sh
# PanelMenu must be placed by the shell, inside the screen's free area.
# Measured on Rift 1.0.12 (Plasma 6, Wayland): a PlasmaCore.Dialog of type
# PopupMenu does not keep the x the menu asks for, so the clock and power
# menus ran past the right edge of the screen. AppletPopup keeps it.
#   tst_panelmenu_placement.sh <shell/lib directory>
set -eu
lib=$1
menu="$lib/qml/PanelMenu.qml"
fail=0
code() { grep -v '^[[:space:]]*//' "$1"; }

if code "$menu" | grep -q 'type: PlasmaCore.Dialog.PopupMenu'; then
    echo "FAIL: PanelMenu is a PopupMenu dialog; its position is not kept on Wayland"; fail=1
fi
code "$menu" | grep -q 'type: PlasmaCore.Dialog.AppletPopup' \
    || { echo "FAIL: PanelMenu is not an AppletPopup dialog"; fail=1; }
code "$menu" | grep -q 'ActiveOutput.availableArea(' \
    || { echo "FAIL: PanelMenu does not clamp to the screen's available area"; fail=1; }
code "$lib/src/activeoutput.h" | grep -q 'Q_INVOKABLE QRect availableArea(QQuickItem' \
    || { echo "FAIL: ActiveOutput.availableArea(item) is missing"; fail=1; }

[ "$fail" -eq 0 ] && echo "ok: PanelMenu is an AppletPopup clamped to the available area"
exit "$fail"
