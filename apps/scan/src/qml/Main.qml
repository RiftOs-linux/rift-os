// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

// Scan's window: the settings on the left, the picture in the middle and
// the pages scanned so far in a strip under it. Every colour and size
// comes from Tokens.

import QtQuick
import QtQuick.Controls as QQC2
import QtCore
import QtQuick.Dialogs
import QtQuick.Layouts
import org.rift.ui

MicaWindow {
    id: root

    width: 980
    height: 680
    minimumWidth: 640
    minimumHeight: 480
    title: i18n("Scan")
    visible: true
    // a screen too small for the page: the window opens maximized
    Component.onCompleted: {
        if (width > Screen.desktopAvailableWidth * 0.9 || height > Screen.desktopAvailableHeight * 0.9)
            showMaximized()
    }

    readonly property var resolutions: [75, 150, 300, 600]
    readonly property var formats: ["pdf", "jpg", "png"]

    function indexOfValue(list, value) {
        const at = list.indexOf(value)
        return at < 0 ? 0 : at
    }

    FileDialog {
        id: saveDialog
        fileMode: FileDialog.SaveFile
        title: i18n("Save the scan")
        defaultSuffix: scan.format
        nameFilters: [i18n("PDF document (*.pdf)"), i18n("JPEG picture (*.jpg)"), i18n("PNG picture (*.png)")]
        selectedNameFilter.index: root.indexOfValue(root.formats, scan.format)
        onAccepted: scan.saveTo(selectedFile)
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: Tokens.s5
        spacing: Tokens.s5

        // --- settings -------------------------------------------------------
        Card {
            Layout.preferredWidth: 270
            Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent
                spacing: Tokens.s3

                QQC2.Label {
                    text: i18nc("@label", "Scanner")
                    font: Tokens.bodyStrong
                    color: Tokens.textPrimary
                }
                QQC2.ComboBox {
                    id: deviceBox
                    Layout.fillWidth: true
                    enabled: !scan.busy && scan.devices.length > 0
                    model: scan.devices
                    textRole: "label"
                    valueRole: "id"
                    displayText: scan.searching ? i18n("Looking for scanners…")
                                 : scan.devices.length === 0 ? i18n("No scanner found") : currentText
                    currentIndex: {
                        for (let i = 0; i < scan.devices.length; ++i)
                            if (scan.devices[i].id === scan.device)
                                return i
                        return -1
                    }
                    onActivated: scan.device = currentValue
                    Accessible.name: i18nc("@label", "Scanner")
                }
                AccentButton {
                    accent: false
                    Layout.fillWidth: true
                    text: i18nc("@action:button", "Look for scanners")
                    enabled: !scan.busy && !scan.searching
                    onClicked: scan.refresh()
                }

                QQC2.Label {
                    Layout.topMargin: Tokens.s3
                    text: i18nc("@label", "Color")
                    font: Tokens.bodyStrong
                    color: Tokens.textPrimary
                }
                QQC2.ComboBox {
                    Layout.fillWidth: true
                    model: scan.canGray ? [i18n("Color"), i18n("Grayscale")] : [i18n("Color")]
                    currentIndex: scan.color || !scan.canGray ? 0 : 1
                    onActivated: scan.color = currentIndex === 0
                    Accessible.name: i18nc("@label", "Color")
                }

                QQC2.Label {
                    Layout.topMargin: Tokens.s3
                    text: i18nc("@label", "Resolution")
                    font: Tokens.bodyStrong
                    color: Tokens.textPrimary
                }
                QQC2.ComboBox {
                    Layout.fillWidth: true
                    model: root.resolutions.map(dpi => i18n("%1 dpi", dpi))
                    currentIndex: root.indexOfValue(root.resolutions, scan.resolution)
                    onActivated: scan.resolution = root.resolutions[currentIndex]
                    Accessible.name: i18nc("@label", "Resolution")
                }

                QQC2.Label {
                    Layout.topMargin: Tokens.s3
                    text: i18nc("@label", "Save as")
                    font: Tokens.bodyStrong
                    color: Tokens.textPrimary
                }
                QQC2.ComboBox {
                    Layout.fillWidth: true
                    model: [i18n("PDF"), i18n("JPEG"), i18n("PNG")]
                    currentIndex: root.indexOfValue(root.formats, scan.format)
                    onActivated: scan.format = root.formats[currentIndex]
                    Accessible.name: i18nc("@label", "Save as")
                }

                Item { Layout.fillHeight: true }

                AccentButton {
                    accent: false
                    Layout.fillWidth: true
                    text: i18nc("@action:button", "Preview")
                    enabled: !scan.busy && scan.device !== ""
                    onClicked: scan.preview()
                }
                AccentButton {
                    Layout.fillWidth: true
                    text: scan.document.count > 0 ? i18nc("@action:button", "Scan another page")
                                                  : i18nc("@action:button", "Scan")
                    enabled: !scan.busy && scan.device !== ""
                    onClicked: scan.scan()
                }
                AccentButton {
                    accent: false
                    Layout.fillWidth: true
                    visible: scan.busy
                    text: i18nc("@action:button", "Cancel")
                    onClicked: scan.cancel()
                }
            }
        }

        // --- picture and pages ---------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Tokens.s4

            InfoBar {
                Layout.fillWidth: true
                visible: scan.message !== ""
                severity: scan.messageIsError ? InfoBar.Error : InfoBar.Success
                title: scan.message
                onCloseClicked: scan.dismissMessage()
            }

            Card {
                Layout.fillWidth: true
                Layout.fillHeight: true
                padding: Tokens.s3

                Image {
                    id: picture
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    source: scan.shown
                    cache: false
                    asynchronous: true
                    visible: scan.shown.toString() !== ""
                    Accessible.role: Accessible.Graphic
                    Accessible.name: i18n("The scanned picture")
                }
                ColumnLayout {
                    anchors.centerIn: parent
                    visible: scan.shown.toString() === "" && !scan.busy
                    spacing: Tokens.s3
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: scan.devices.length === 0 && !scan.searching ? i18n("No scanner found") : i18n("Ready to scan")
                        font: Tokens.subtitle
                        color: Tokens.textPrimary
                    }
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        horizontalAlignment: Text.AlignHCenter
                        Layout.maximumWidth: 360
                        wrapMode: Text.Wrap
                        text: scan.devices.length === 0 && !scan.searching
                              ? i18n("Turn your scanner on and connect it to your network or to a USB port, then look again.")
                              : i18n("Put your page in the scanner, then press Preview or Scan.")
                        font: Tokens.body
                        color: Tokens.textSecondary
                    }
                }
                ColumnLayout {
                    anchors.centerIn: parent
                    visible: scan.busy
                    spacing: Tokens.s3
                    QQC2.BusyIndicator {
                        Layout.alignment: Qt.AlignHCenter
                        running: scan.busy
                    }
                    QQC2.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: scan.task
                        font: Tokens.body
                        color: Tokens.textPrimary
                    }
                }
            }

            // the pages scanned so far
            RowLayout {
                Layout.fillWidth: true
                spacing: Tokens.s4
                visible: scan.document.count > 0

                ListView {
                    id: strip
                    Layout.fillWidth: true
                    Layout.preferredHeight: 96
                    orientation: ListView.Horizontal
                    spacing: Tokens.s3
                    clip: true
                    model: scan.document.pages
                    delegate: Rectangle {
                        required property int index
                        required property string modelData
                        width: 70
                        height: 92
                        radius: Tokens.radiusControl
                        color: Tokens.bgCardSolid
                        border.width: scan.shown.toString().indexOf(modelData) >= 0 ? 2 : 1
                        border.color: scan.shown.toString().indexOf(modelData) >= 0 ? Tokens.accent : Tokens.strokeCard
                        Image {
                            anchors.fill: parent
                            anchors.margins: 4
                            source: "file://" + parent.modelData
                            fillMode: Image.PreserveAspectFit
                            sourceSize.height: 160
                            asynchronous: true
                        }
                        QQC2.Label {
                            anchors.left: parent.left
                            anchors.bottom: parent.bottom
                            anchors.margins: 6
                            text: parent.index + 1
                            font: Tokens.caption
                            color: Tokens.textSecondary
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: scan.showPage(parent.index)
                        }
                        QQC2.ToolButton {
                            anchors.top: parent.top
                            anchors.right: parent.right
                            width: 24
                            height: 24
                            icon.name: "edit-delete"
                            onClicked: scan.document.removePage(parent.index)
                            Accessible.name: i18nc("@action:button", "Remove this page")
                        }
                    }
                }
                ColumnLayout {
                    spacing: Tokens.s3
                    AccentButton {
                        text: i18nc("@action:button", "Save…")
                        enabled: !scan.busy
                        onClicked: {
                            saveDialog.currentFile = "file://" + StandardPaths.writableLocation(StandardPaths.DocumentsLocation) + "/" + scan.suggestedName()
                            saveDialog.open()
                        }
                    }
                    AccentButton {
                        accent: false
                        text: i18nc("@action:button", "Start over")
                        enabled: !scan.busy
                        onClicked: scan.document.clear()
                    }
                }
            }
        }
    }
}
