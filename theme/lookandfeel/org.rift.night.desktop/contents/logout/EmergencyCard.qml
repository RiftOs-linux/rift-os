// Ctrl+click on Power: restart right now, after one plain warning. It sits
// over the security screen and takes all the input while it is up.
import QtQuick
import QtQuick.Templates as T
import org.rift.signin

FocusScope {
    id: card

    signal confirmed()
    signal closed()

    function open() {
        visible = true
        forceActiveFocus()
    }

    function close() {
        visible = false
        closed()
    }

    visible: false
    Keys.onEscapePressed: card.close()
    Keys.onReturnPressed: card.confirmed()
    Keys.onEnterPressed: card.confirmed()

    // the dim also swallows clicks and the wheel
    Rectangle {
        anchors.fill: parent
        color: RiftPalette.highContrast ? "#000000" : Qt.rgba(0.047059, 0.047059, 0.047059, 0.72)
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 2 * RiftPalette.edge, Math.round(456 * RiftPalette.textScale))
        height: body.implicitHeight + 48
        radius: 12
        color: RiftPalette.flyoutFill
        border.width: 1
        border.color: RiftPalette.flyoutBorder

        Column {
            id: body
            anchors.fill: parent
            anchors.margins: 24
            spacing: 12

            Text {
                width: parent.width
                text: Strings.tr.emergencyRestart
                color: RiftPalette.text
                wrapMode: Text.WordWrap
                font.family: RiftPalette.displayFamily
                font.weight: Font.DemiBold
                font.pixelSize: Math.round(20 * RiftPalette.textScale)
            }

            Text {
                width: parent.width
                text: Strings.tr.emergencyWarning
                color: RiftPalette.textSecondary
                wrapMode: Text.WordWrap
                font.family: RiftPalette.family
                font.pixelSize: Math.round(14 * RiftPalette.textScale)
            }

            Row {
                anchors.right: parent.right
                spacing: 8
                topPadding: 8

                Repeater {
                    model: [
                        { id: "emergencyOk", text: Strings.tr.ok, accent: true },
                        { id: "emergencyCancel", text: Strings.tr.cancel, accent: false }
                    ]
                    delegate: T.AbstractButton {
                        id: button
                        required property var modelData
                        objectName: modelData.id
                        width: Math.max(96, label.implicitWidth + 32)
                        height: 36
                        hoverEnabled: true
                        focusPolicy: Qt.NoFocus
                        Accessible.role: Accessible.Button
                        Accessible.name: modelData.text
                        onClicked: {
                            if (modelData.accent)
                                card.confirmed()
                            else
                                card.close()
                        }
                        background: Rectangle {
                            radius: RiftPalette.controlRadius
                            color: button.modelData.accent
                                   ? (button.pressed ? Qt.darker(RiftPalette.accent, 1.2) : RiftPalette.accent)
                                   : (button.hovered ? RiftPalette.hoverFill : "transparent")
                            border.width: button.modelData.accent ? 0 : 1
                            border.color: RiftPalette.ring
                        }
                        contentItem: Text {
                            id: label
                            text: button.modelData.text
                            color: RiftPalette.text
                            font.family: RiftPalette.family
                            font.weight: Font.DemiBold
                            font.pixelSize: Math.round(14 * RiftPalette.textScale)
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }
        }
    }
}
