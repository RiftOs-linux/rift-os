// The menu of a tile: unpin, resize (small, medium, wide, large), the
// taskbar, app settings, uninstall.
import QtQuick
import org.rift.shell

RiftMenu {
    id: menu

    property var backend: null
    property string appId: ""
    property string size: "medium"
    readonly property bool onTaskbar: backend && appId !== "" ? backend.isOnTaskbar(appId) : false
    readonly property bool isApp: appId.indexOf("://") < 0

    signal resize(string id, string size)

    function openFor(id, currentSize, at) {
        appId = id
        size = currentSize
        popup(at.x, at.y)
    }

    RiftMenuItem {
        objectName: "unpinTile"
        text: i18nd("rift_shell_start", "Unpin from Start")
        icon.name: "window-unpin"
        onTriggered: menu.backend.unpin(menu.appId)
    }
    RiftMenu {
        id: sizes
        title: i18nd("rift_shell_start", "Resize")
        RiftMenuItem {
            objectName: "tileSmall"
            text: i18ndc("rift_shell_start", "tile size", "Small")
            checkable: true
            checked: menu.size === "small"
            onTriggered: menu.resize(menu.appId, "small")
        }
        RiftMenuItem {
            objectName: "tileMedium"
            text: i18ndc("rift_shell_start", "tile size", "Medium")
            checkable: true
            checked: menu.size === "medium"
            onTriggered: menu.resize(menu.appId, "medium")
        }
        RiftMenuItem {
            objectName: "tileWide"
            text: i18ndc("rift_shell_start", "tile size", "Wide")
            checkable: true
            checked: menu.size === "wide"
            onTriggered: menu.resize(menu.appId, "wide")
        }
        RiftMenuItem {
            objectName: "tileLarge"
            text: i18ndc("rift_shell_start", "tile size", "Large")
            checkable: true
            checked: menu.size === "large"
            onTriggered: menu.resize(menu.appId, "large")
        }
    }
    RiftMenuItem {
        objectName: "tilePinToTaskbar"
        text: menu.onTaskbar ? i18nd("rift_shell_start", "Unpin from taskbar") : i18nd("rift_shell_start", "Pin to taskbar")
        icon.name: "pin"
        onTriggered: menu.backend.setOnTaskbar(menu.appId, !menu.onTaskbar)
    }
    RiftMenuSeparator {}
    RiftMenuItem {
        text: i18nd("rift_shell_start", "App settings")
        icon.name: "configure"
        visible: menu.isApp
        height: visible ? implicitHeight : 0
        onTriggered: menu.backend.appSettings(menu.appId)
    }
    RiftMenuItem {
        text: i18nd("rift_shell_start", "Uninstall")
        icon.name: "edit-delete"
        visible: menu.isApp
        height: visible ? implicitHeight : 0
        onTriggered: menu.backend.uninstall(menu.appId)
    }
}
