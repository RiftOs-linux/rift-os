// The shell's menu: Rift acrylic, 8 px corners, 4 px padding, rows of 32
// px. It opens in a window of its own, so it can leave the taskbar or the
// flyout it belongs to; KWin slides that window in (rift_popups), so the
// menu itself only fades, quickly.
//
//   RiftMenu {
//       id: menu
//       RiftMenuItem { text: i18nd("rift_shell_x", "Unpin from taskbar"); icon.name: "window-unpin" }
//       RiftMenuSeparator {}
//       RiftMenuItem { text: i18nd("rift_shell_x", "Close window"); shortcutText: "Alt+F4" }
//   }
//   ... menu.popup()
import QtQuick
import QtQuick.Templates as T
import org.rift.ui
import org.rift.shell

T.Menu {
    id: menu

    popupType: T.Popup.Window
    padding: Tokens.sizeMenuPadding
    margins: 0
    overlap: 4
    implicitWidth: Math.max(implicitBackgroundWidth + leftInset + rightInset,
                            contentWidth + leftPadding + rightPadding, 200)
    implicitHeight: Math.max(implicitBackgroundHeight + topInset + bottomInset,
                             contentHeight + topPadding + bottomPadding)

    delegate: RiftMenuItem {}

    contentItem: ListView {
        implicitHeight: contentHeight
        implicitWidth: {
            let w = 0
            for (let i = 0; i < count; ++i) {
                const item = itemAtIndex(i)
                if (item)
                    w = Math.max(w, item.implicitWidth)
            }
            return w
        }
        model: menu.contentModel
        interactive: Window.window ? contentHeight + menu.topPadding + menu.bottomPadding > Window.window.height : false
        clip: true
        currentIndex: menu.currentIndex
        keyNavigationEnabled: true
    }

    background: AcrylicSurface {
        implicitWidth: 200
        implicitHeight: Tokens.sizeMenuItem
        radius: ShellTokens.radiusFlyout
    }

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: ShellTokens.durationFaster }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; from: 1; to: 0; duration: ShellTokens.durationFaster }
    }
}
