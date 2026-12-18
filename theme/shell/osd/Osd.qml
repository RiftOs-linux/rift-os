// The Rift on-screen display: a window with no frame of its own. What it
// shows is in OsdItem.qml. plasmashell places it, against the taskbar on
// the screen in use (Rift's plasma-workspace, patch 0007): on Wayland only
// it can, and it knows where the panels are. shadowMargin tells it how much
// clear room is around the pill, so the gap counts from the pill.
//
// plasmashell creates it once and drives it through the properties below
// (keep their names and types: a build test compares them with the stock
// Osd.qml and with what plasmashell sets). At every show plasmashell sets
// animateOpacity false, opacity 1, visible true, then animateOpacity true
// and opacity 0, and hides the window again after `timeout` ms. The fade
// is done by OsdItem on the content; the window stays opaque until the
// end so a compositor that honours window opacity shows the same thing.
//
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.volume
import org.rift.shell

PlasmaCore.Dialog {
    id: root

    property alias timeout: osd.timeout
    property alias osdValue: osd.osdValue
    property alias osdMaxValue: osd.osdMaxValue
    property alias osdAdditionalText: osd.osdAdditionalText
    property alias icon: osd.icon
    property alias showingProgress: osd.showingProgress
    property bool animateOpacity: false
    // read by plasmashell when it places the window
    readonly property int shadowMargin: osd.shadowRoom

    location: PlasmaCore.Types.Floating
    type: PlasmaCore.Dialog.OnScreenDisplay
    backgroundHints: PlasmaCore.Dialog.NoBackground
    // no `flags` here: assigning them drops the OnScreenDisplay role, and KWin
    // then stacks the OSD under fullscreen games
    hideOnWindowDeactivate: false
    // clicks go through, except on the media card's buttons
    outputOnly: !osd.interactive

    mainItem: OsdItem {
        id: osd
        shownWindow: root.visible

        // the volume keys: a short sound on the output in use, once per
        // press, and once more when a held key lets go
        VolumeFeedback { id: feedback }
        // one volume key press calls volumeChanged twice with the same value
        QtObject {
            id: lastVolume
            property real value: -1
            property double at: 0
        }
        VolumeChime {
            id: chime
            objectName: "volumeChime"
            enabled: ShellSettings.volumeChime
            onRing: {
                const sink = PreferredDevice.sink;
                if (sink && !sink.muted && osd.number > 0 && !osd.icon.startsWith("audio-volume-muted"))
                    feedback.play(sink.index);
            }
        }
    }

    onAnimateOpacityChanged: {
        if (animateOpacity) {
            osd.show();
            if (osd.volume) {
                const now = Date.now();
                if (osd.number !== lastVolume.value || now - lastVolume.at > 100)
                    chime.changed();
                lastVolume.value = osd.number;
                lastVolume.at = now;
            }
        }
    }

    onVisibleChanged: {
        if (visible) {
            osd.show();
        } else {
            osd.hidden();
        }
    }

    // opaque until plasmashell hides the window
    Behavior on opacity {
        enabled: root.animateOpacity
        SequentialAnimation {
            PauseAnimation { duration: root.timeout }
            NumberAnimation { duration: 0 }
        }
    }
}
