// The far right of the taskbar: an 8 px strip that shows the desktop (or
// brings the windows back) on a click. Nothing is drawn until the pointer
// is on it; then a short vertical line fades in.
import QtQuick
import org.rift.shell

Item {
    id: corner

    // at the bottom end of a taskbar on a side of the screen
    property bool vertical: false

    width: ShellTokens.showDesktopWidth
    // up to the screen's corner
    containmentMask: EdgeReach {
        target: corner
        top: corner.vertical ? 0 : ShellTokens.taskbarHeight
        left: corner.vertical ? ShellTokens.taskbarHeight : 0
        right: ShellTokens.taskbarHeight
        bottom: ShellTokens.taskbarHeight
    }
    Accessible.role: Accessible.Button
    Accessible.name: i18nd("rift_shell_clock", "Show desktop")

    Rectangle {
        anchors.centerIn: parent
        width: corner.vertical ? 16 : 1
        height: corner.vertical ? 1 : 16
        color: Qt.alpha(ShellTokens.taskbarText, 0.3)
        opacity: hover.hovered ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: ShellTokens.durationFast } }
    }

    HoverHandler { id: hover }
    TapHandler {
        onTapped: Launcher.invokeShortcut("kwin", "Show Desktop")
    }
}
