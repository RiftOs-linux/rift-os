// SPDX-License-Identifier: GPL-3.0-or-later
// Personalization > Lock screen: the picture on the lock screen and whether
// the sign-in screen shows it too. When the screen locks is decided in one
// place, Power, and this page leads there.
import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import org.rift.settings

PageScaffold {
    id: page

    crumbs: [{ text: i18nc("@title settings category", "Personalization"), target: "personalization" },
             { text: i18nc("@title settings page", "Lock screen") }]

    LockScreenSettings { id: lock }
    // the pictures of the system, and the Pictures folder
    BackgroundSettings { id: background }

    readonly property bool riftPicture: lock.image.toString() === ""
    readonly property url riftWallpaper: background.wallpapers.length > 0 ? background.wallpapers[0].preview : ""

    // recent pictures first, then the pictures of the system
    readonly property var tiles: {
        const list = []
        const seen = {}
        for (const url of lock.recentImages) {
            const key = url.toString()
            if (!seen[key]) {
                seen[key] = true
                list.push({ url: key, preview: url, name: "" })
            }
        }
        // a wallpaper of the system is a folder of sizes: the lock screen
        // takes a picture, the one the preview shows
        for (const w of background.wallpapers) {
            const key = w.preview.toString()
            if (!seen[key] && list.length < 9) {
                seen[key] = true
                list.push({ url: key, preview: w.preview, name: w.name })
            }
        }
        return list
    }

    Rectangle {
        Layout.alignment: Qt.AlignHCenter
        Layout.bottomMargin: Theme.s3
        implicitWidth: 320
        implicitHeight: 200
        radius: Theme.radiusOverlay
        color: Theme.backdropSolid
        clip: true
        Accessible.role: Accessible.Graphic
        Accessible.name: i18nc("@info", "Lock screen preview")
        Image {
            anchors.fill: parent
            source: page.riftPicture ? page.riftWallpaper : lock.image
            sourceSize: Qt.size(640, 400)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }
        Column {
            anchors { top: parent.top; topMargin: 28; horizontalCenter: parent.horizontalCenter }
            Text {
                visible: lock.showClock
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(new Date(), Qt.locale().timeFormat(Locale.ShortFormat))
                font.family: Theme.body.family
                font.pixelSize: 40
                font.weight: Font.DemiBold
                color: "#f1f1f1"
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: lock.showDate
                text: new Date().toLocaleDateString(Qt.locale(), Locale.LongFormat)
                font: Theme.caption
                color: "#f1f1f1"
            }
        }
    }

    Card {
        Layout.fillWidth: true
        searchId: "lock-picture"
        iconName: "org.rift.settings-lock-screen"
        iconFallback: "system-lock-screen"
        title: i18nc("@title", "Personalize your lock screen")
        description: page.riftPicture ? i18nc("@info", "The Rift picture") : i18nc("@info", "Your picture")
        Button {
            anchors.verticalCenter: parent ? parent.verticalCenter : undefined
            visible: !page.riftPicture
            text: i18nc("@action:button", "Use the Rift picture")
            onClicked: lock.useRiftPicture()
        }
        Button {
            anchors.verticalCenter: parent ? parent.verticalCenter : undefined
            text: i18nc("@action:button", "Browse photos")
            onClicked: photoDialog.open()
        }
    }

    Flow {
        Layout.fillWidth: true
        Layout.topMargin: Theme.s1
        spacing: Theme.s2
        visible: page.tiles.length > 0
        Repeater {
            model: page.tiles
            delegate: BackgroundTile {
                required property var modelData
                source: modelData.preview
                label: modelData.name
                selected: lock.image.toString() === modelData.url
                onClicked: lock.setPicture(modelData.url)
            }
        }
    }

    ToggleCard {
        id: onSignIn
        Layout.fillWidth: true
        Layout.topMargin: Theme.s3
        searchId: "sign-in-picture"
        iconName: "org.rift.settings-lock-screen"
        iconFallback: "system-lock-screen"
        title: i18nc("@title", "Show the lock screen picture on the sign-in screen")
        description: page.riftPicture ? i18nc("@info", "The sign-in screen shows the Rift picture already")
                                      : i18nc("@info", "Anyone who can see this PC can see the picture. Needs root access.")
        enabled: !page.riftPicture && !lock.busy
        checked: lock.onSignIn || page.riftPicture
        onCheckedChanged: if (enabled && checked !== lock.onSignIn) lock.setOnSignIn(checked)
    }

    SectionHeader { text: i18nc("@title:group", "Lock screen content") }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "lock-clock"
        iconName: "org.rift.settings-lock-screen"
        iconFallback: "clock"
        title: i18nc("@title", "Show the clock")
        checked: lock.showClock
        onToggled: lock.showClock = checked
    }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "lock-date"
        iconName: "org.rift.settings-lock-screen"
        iconFallback: "view-calendar"
        title: i18nc("@title", "Show the date")
        checked: lock.showDate
        onToggled: lock.showDate = checked
    }
    ToggleCard {
        Layout.fillWidth: true
        searchId: "lock-media"
        iconName: "org.rift.settings-lock-screen"
        iconFallback: "multimedia-player"
        title: i18nc("@title", "Show the media card")
        checked: lock.showMediaControls
        onToggled: lock.showMediaControls = checked
    }

    SectionHeader { text: i18nc("@title:group", "Related settings") }
    NavCard {
        Layout.fillWidth: true
        searchId: "screen-timeout"
        iconName: "org.rift.settings-power"
        iconFallback: "battery"
        title: i18nc("@title", "Screen timeout")
        description: i18nc("@info", "The screen locks when it turns off")
        target: "system/power"
    }
    NavCard {
        Layout.fillWidth: true
        iconName: "org.rift.settings-background"
        iconFallback: "preferences-desktop-wallpaper"
        title: i18nc("@title settings page", "Background")
        target: "personalization/background"
    }

    FileDialog {
        id: photoDialog
        title: i18nc("@title:window", "Choose a photo")
        fileMode: FileDialog.OpenFile
        currentFolder: background.picturesFolder()
        nameFilters: [i18nc("@item file type", "Pictures (*.jpg *.jpeg *.png *.webp)")]
        onAccepted: lock.setPicture(selectedFile)
    }

    ContentDialog {
        id: signInError
        title: i18nc("@title:window", "Couldn't change the sign-in screen")
        closeText: i18nc("@action:button", "Close")
    }

    Connections {
        target: lock
        function onSignInFailed(reason) {
            // the switch goes back to what is true
            onSignIn.checked = Qt.binding(() => lock.onSignIn || page.riftPicture)
            if (reason === "cancelled")
                return
            signInError.text = reason === "picture"
                ? i18n("The sign-in screen can show PNG, JPEG and WebP pictures up to 32 MB. Your lock screen still has this picture.")
                : i18n("Something went wrong. Your lock screen still has this picture.")
            signInError.open()
        }
    }
}
