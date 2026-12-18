// The account name field, shown only when SDDM lists no account at all
// (every account hidden): the same look as the password field.
//
// Out: accepted() on Enter (TextField's own signal)
import QtQuick
import QtQuick.Controls.Basic as Basic
import org.rift.signin

Basic.TextField {
    id: field

    readonly property string placeholderWord: ({ fr: "Nom d'utilisateur", es: "Nombre de usuario",
                                                 de: "Benutzername", pt_BR: "Nome de usuário",
                                                 it: "Nome utente" })[Strings.language] || "User name"

    implicitWidth: Math.round(300 * RiftPalette.textScale)
    implicitHeight: Math.round(36 * RiftPalette.textScale)
    leftPadding: 12
    rightPadding: 12
    placeholderText: placeholderWord
    placeholderTextColor: RiftPalette.textSecondary
    color: RiftPalette.text
    selectionColor: RiftPalette.accent
    selectedTextColor: RiftPalette.textOnAccent
    font.family: RiftPalette.family
    font.pixelSize: Math.round(14 * RiftPalette.textScale)
    verticalAlignment: TextInput.AlignVCenter
    inputMethodHints: Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText | Qt.ImhPreferLowercase
    maximumLength: 256
    Accessible.name: placeholderWord

    background: Rectangle {
        radius: RiftPalette.fieldRadius
        color: RiftPalette.fieldFill
        border.width: RiftPalette.highContrast && field.activeFocus ? RiftPalette.focusWidth : 1
        border.color: RiftPalette.highContrast && field.activeFocus ? RiftPalette.focus
                                                                    : RiftPalette.fieldBorder

        // the accent line when the field has focus
        Rectangle {
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: RiftPalette.fieldRadius / 2
            anchors.rightMargin: RiftPalette.fieldRadius / 2
            height: 2
            radius: 1
            color: RiftPalette.accent
            opacity: field.activeFocus && !RiftPalette.highContrast ? 1 : 0
            Behavior on opacity {
                NumberAnimation { duration: Motion.fast }
            }
        }
    }
}
