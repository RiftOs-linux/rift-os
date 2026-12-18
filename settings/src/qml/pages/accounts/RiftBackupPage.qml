// SPDX-License-Identifier: GPL-3.0-or-later
// Accounts › Rift backup: what this PC syncs with the Rift account. Each
// switch is a category of settings; "Remember my apps" sends the list of
// installed apps to the Store library. Passwords and Wi-Fi wait for
// end-to-end encryption and say so.
import QtQuick
import QtQuick.Layouts
import org.rift.settings
import org.rift.account

PageScaffold {
    id: page

    property string failure: ""

    crumbs: [{ text: i18nc("@title settings category", "Accounts"), target: "accounts" },
             { text: i18nc("@title settings page", "Rift account"), target: "accounts/rift-account" },
             { text: i18nc("@title settings page", "Rift backup") }]

    Component.onCompleted: RiftAccount.refresh()

    Connections {
        target: RiftAccount
        function onActionFailed(action, code) { page.failure = code }
    }

    function syncedText(iso) {
        if (iso === "")
            return i18nc("@info", "Not synced yet")
        const when = new Date(iso)
        const today = new Date()
        const time = when.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
        if (when.toDateString() === today.toDateString())
            return i18nc("@info %1 is a time", "Last synced today at %1", time)
        return i18nc("@info %1 is a date, %2 a time", "Last synced %1 at %2",
                     when.toLocaleDateString(Qt.locale(), Locale.ShortFormat), time)
    }

    AccountErrorBar {
        Layout.fillWidth: true
        Layout.bottomMargin: Theme.s3
        code: page.failure !== "" ? page.failure : RiftAccount.error
        onClosed: page.failure = ""
    }

    Card {
        Layout.fillWidth: true
        searchId: "sync-status"
        iconName: "folder-sync"
        title: RiftAccount.syncing ? i18nc("@label", "Syncing…") : page.syncedText(RiftAccount.lastSync)
        description: RiftAccount.email
        enabled: RiftAccount.signedIn

        Button {
            text: i18nc("@action:button", "Sync now")
            enabled: RiftAccount.signedIn && !RiftAccount.syncing
            onClicked: RiftAccount.syncNow()
        }
    }

    SectionHeader { text: i18nc("@title", "Remember my preferences") }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "sync-settings"
        iconName: "folder-sync"
        title: i18nc("@label", "Sync my settings")
        description: i18nc("@info", "Your Rift settings follow you to every PC signed in to this account. Passwords and Wi-Fi networks never leave this PC.")
        enabled: RiftAccount.signedIn
        checked: RiftAccount.sync.settings !== false
        onToggled: RiftAccount.setSync("settings", checked)
    }

    Repeater {
        model: [
            { id: "personalization", icon: "preferences-desktop-theme-global",
              title: i18nc("@label", "Personalization"),
              text: i18nc("@info", "Theme, colors, accent color and wallpaper") },
            { id: "taskbar", icon: "org.rift.settings-taskbar", fallback: "preferences-desktop",
              title: i18nc("@label", "Taskbar"),
              text: i18nc("@info", "Pinned apps, size and alignment of the taskbar") },
            { id: "language", icon: "preferences-desktop-locale",
              title: i18nc("@label", "Language preferences"),
              text: i18nc("@info", "Display language, formats and keyboard layouts") },
            { id: "accessibility", icon: "preferences-desktop-accessibility",
              title: i18nc("@label", "Accessibility"),
              text: i18nc("@info", "Text size, cursor, keyboard and mouse keys, magnifier, color filters") },
            { id: "system", icon: "preferences-system",
              title: i18nc("@label", "Other settings"),
              text: i18nc("@info", "Sound, notifications, power, privacy, default apps, multitasking and more") }
        ]
        delegate: ToggleCard {
            required property var modelData
            Layout.fillWidth: true
            searchId: "sync-" + modelData.id
            iconName: modelData.icon
            iconFallback: modelData.fallback || ""
            title: modelData.title
            description: modelData.text
            enabled: RiftAccount.signedIn && RiftAccount.sync.settings !== false
            checked: RiftAccount.sync[modelData.id] !== false
            onToggled: RiftAccount.setSync(modelData.id, checked)
        }
    }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "sync-passwords"
        iconName: "dialog-password"
        title: i18nc("@label", "Passwords and Wi-Fi networks")
        description: i18nc("@info", "Coming later. They will be encrypted on this PC so only your devices can read them.")
        enabled: false
        checked: false
    }

    SectionHeader { text: i18nc("@title", "Apps") }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "sync-apps"
        iconName: "org.rift.store"
        iconFallback: "system-software-install"
        title: i18nc("@label", "Remember my apps")
        description: i18nc("@info", "Lists the apps on this PC in your Store library, so you can install them on your other PCs.")
        enabled: RiftAccount.signedIn
        checked: RiftAccount.sync.apps !== false
        onToggled: RiftAccount.setSync("apps", checked)
    }
}
