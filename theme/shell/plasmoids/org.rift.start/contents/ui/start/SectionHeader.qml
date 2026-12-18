// "Pinned", "Recommended", "All apps": the title in Body strong on the
// left, optional link buttons on the right (a second one before the main
// button, e.g. Cybersecurity next to All apps).
import QtQuick
import org.rift.ui
import org.rift.shell

Item {
    id: header

    property string title: ""
    property string buttonText: ""
    property bool buttonBack: false
    property string secondButtonText: ""
    property bool secondButtonBack: false
    readonly property Item button: button
    readonly property Item secondButton: secondButton
    signal buttonClicked()
    signal secondButtonClicked()

    implicitHeight: 32

    Text {
        anchors { left: parent.left; leftMargin: 4; verticalCenter: parent.verticalCenter }
        text: header.title
        font: Tokens.bodyStrong
        color: ShellTokens.text
    }
    Row {
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: 8
        TextLinkButton {
            id: secondButton
            objectName: "sectionSecondButton"
            visible: header.secondButtonText !== ""
            text: header.secondButtonText
            back: header.secondButtonBack
            onClicked: header.secondButtonClicked()
        }
        TextLinkButton {
            id: button
            objectName: "sectionButton"
            visible: header.buttonText !== ""
            text: header.buttonText
            back: header.buttonBack
            onClicked: header.buttonClicked()
        }
    }
}
