// The panel of OnScreenKeyboard.qml, kept apart so a missing
// VirtualKeyboard module only fails this Loader.
import QtQuick
import QtQuick.VirtualKeyboard

Rectangle {
    id: frame

    width: parent ? parent.width : 0
    height: panel.height + 12
    color: RiftPalette.highContrast ? "#000000" : RiftPalette.nightHigh

    Behavior on y {
        NumberAnimation { duration: Motion.normal; easing.type: Motion.enter }
    }

    Rectangle {
        anchors.top: parent.top
        width: parent.width
        height: 1
        color: RiftPalette.flyoutBorder
    }

    // a key pressed (a key types when let go)
    signal touched()

    InputPanel {
        id: panel
        y: 12
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(parent.width, 960)
    }

    // over the keys without taking their presses: it only watches
    Item {
        anchors.fill: panel
        TapHandler {
            gesturePolicy: TapHandler.DragThreshold
            onPressedChanged: if (pressed) frame.touched()
        }
    }
}
