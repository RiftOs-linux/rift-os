// Yes and No: 200 x 32, radius 4; Yes is filled with the accent.
import QtQuick
import QtQuick.Templates as T
import org.rift.signin

T.Button {
    id: button

    property bool accent: false
    // PAM is checking: a spinner in place of the word
    property bool busy: false

    implicitWidth: 200
    implicitHeight: 32
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true

    Accessible.role: Accessible.Button
    Accessible.name: text

    Keys.onSpacePressed: clicked()

    contentItem: Text {
        text: button.busy ? "" : button.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        color: button.accent ? RiftPalette.textOnAccent : RiftPalette.text
        opacity: button.enabled ? 1 : 0.5
        font.family: RiftPalette.family
        font.pixelSize: Math.round(14 * RiftPalette.textScale)
        font.weight: button.accent ? Font.DemiBold : Font.Normal
    }

    Spinner {
        anchors.centerIn: parent
        size: 18
        visible: button.busy
    }

    background: Rectangle {
        radius: RiftPalette.controlRadius
        // busy: a quiet fill, so the gray spinner shows
        color: button.busy ? "#1af1f1f1"
               : button.accent
               ? (button.pressed ? RiftPalette.accentPressed
                                 : button.hovered ? RiftPalette.accentHover : RiftPalette.accent)
               : (button.pressed ? RiftPalette.pressFill
                                 : button.hovered ? "#24f1f1f1" : "#1af1f1f1")
        opacity: button.enabled || button.busy ? 1 : 0.5
        border.width: button.visualFocus ? RiftPalette.focusWidth : (button.accent ? 0 : 1)
        border.color: button.visualFocus ? RiftPalette.focus : "#14f1f1f1"
    }
}
