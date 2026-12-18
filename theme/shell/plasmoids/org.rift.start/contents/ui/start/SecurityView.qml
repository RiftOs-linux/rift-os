// The cybersecurity tool catalog of Rift OS 2.0, in the Start menu: the
// authorized-use notice, a search field and category chips over the 42
// tools of the pack. Catalog names, categories and descriptions are shown
// verbatim from tools.json (never translated). Only tools whose executable
// is confirmed in this image have a launcher; the rest say "Not included in
// this ISO" and cannot be clicked. Nothing here runs on its own or takes a
// target: a click on an included tool only opens its local launcher, with
// no arguments.
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.rift.ui
import org.rift.shell

import "../securitycatalog.js" as Catalog
import ".."

FocusScope {
    id: view

    property var backend: null
    property string query: ""
    property string category: ""
    readonly property var filtered: Catalog.filter(view.query, view.category)
    readonly property int resultCount: filtered.length
    readonly property var categoryChoices: [""].concat(Catalog.categories)

    function reset() {
        query = ""
        category = ""
        list.positionViewAtBeginning()
    }
    function focusSearch() {
        field.forceActiveFocus()
        field.cursorPosition = field.text.length
    }
    function focusItems() {
        return [field, list]
    }
    function selectCategory(name) {
        category = name
        list.positionViewAtBeginning()
    }
    function launch(tool) {
        if (tool && tool.available === true && tool.launcherId !== "" && view.backend)
            view.backend.launch(tool.launcherId)
    }
    onQueryChanged: {
        if (field.text !== query)
            field.text = query
        list.currentIndex = filtered.length > 0 ? 0 : -1
    }
    onCategoryChanged: list.currentIndex = filtered.length > 0 ? 0 : -1
    onFilteredChanged: list.currentIndex = filtered.length > 0 ? 0 : -1

    // Authorized-use notice, always above the list
    Rectangle {
        id: notice
        objectName: "securityNotice"
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: noticeRow.implicitHeight + 20
        radius: Tokens.radiusControl
        color: Qt.alpha(ShellTokens.accent, 0.10)
        border.width: 1
        border.color: Qt.alpha(ShellTokens.accent, 0.35)

        Row {
            id: noticeRow
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
            spacing: 10

            Kirigami.Icon {
                width: 20
                height: 20
                source: "security-medium"
                color: ShellTokens.accent
                isMask: true
            }
            Column {
                width: noticeRow.width - 30
                spacing: 2
                Text {
                    objectName: "securityNoticeTitle"
                    width: parent.width
                    text: i18nd("rift_shell_start", "Authorized use only")
                    font: Tokens.bodyStrong
                    color: ShellTokens.text
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
                Text {
                    objectName: "securityNoticeText"
                    width: parent.width
                    text: i18nd("rift_shell_start", "Use these tools only on systems and networks you own or have explicit permission to assess.")
                    font: Tokens.caption
                    color: ShellTokens.textSecondary
                    wrapMode: Text.Wrap
                    textFormat: Text.PlainText
                }
            }
        }
    }

    // Search inside the catalog
    Rectangle {
        id: fieldBox
        anchors { left: parent.left; right: parent.right; top: notice.bottom; topMargin: 10 }
        height: 34
        radius: height / 2
        color: Tokens.fillInputActive
        border.width: 1
        border.color: field.activeFocus ? Qt.alpha(ShellTokens.accent, 0.8) : Tokens.strokeControl

        SearchGlyph {
            id: glass
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            width: 16
            height: 16
            color: ShellTokens.textSecondary
        }
        T.TextField {
            id: field
            objectName: "securitySearchField"
            anchors { left: glass.right; leftMargin: 10; right: parent.right; rightMargin: 14; top: parent.top; bottom: parent.bottom }
            verticalAlignment: TextInput.AlignVCenter
            color: ShellTokens.text
            selectionColor: ShellTokens.accent
            selectedTextColor: ShellTokens.textOnAccent
            font: Tokens.body
            placeholderText: i18nd("rift_shell_start", "Search tools")
            placeholderTextColor: ShellTokens.textSecondary
            onTextEdited: view.query = text
        }
    }

    // Category filter; category names are verbatim catalog data
    Flow {
        id: chips
        objectName: "securityCategoryChips"
        anchors { left: parent.left; right: parent.right; top: fieldBox.bottom; topMargin: 8 }
        spacing: 6

        Repeater {
            model: view.categoryChoices
            delegate: T.AbstractButton {
                id: chip
                required property string modelData
                readonly property bool selected: view.category === chip.modelData
                readonly property string categoryName: modelData
                objectName: "securityCategoryChip"
                implicitWidth: chipLabel.implicitWidth + 20
                implicitHeight: 24
                hoverEnabled: true
                focusPolicy: Qt.NoFocus
                Accessible.name: chip.modelData === "" ? i18nd("rift_shell_start", "All categories") : chip.modelData
                Accessible.checkable: true
                Accessible.checked: chip.selected
                background: Rectangle {
                    radius: Tokens.radiusControl
                    color: chip.selected ? ShellTokens.accent
                         : chip.down ? Tokens.fillControlPressed
                         : chip.hovered ? Tokens.fillControlHover : Tokens.fillControl
                    border.width: 1
                    border.color: chip.selected ? ShellTokens.accent : Tokens.strokeControl
                }
                contentItem: Text {
                    id: chipLabel
                    text: chip.modelData === "" ? i18nd("rift_shell_start", "All categories") : chip.modelData
                    font: Tokens.caption
                    color: chip.selected ? ShellTokens.textOnAccent : ShellTokens.text
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideNone
                    textFormat: Text.PlainText
                }
                onClicked: view.selectCategory(chip.modelData)
            }
        }
    }

    // The tools, in catalog order
    ListView {
        id: list
        objectName: "securityToolList"
        anchors { left: parent.left; right: parent.right; top: chips.bottom; topMargin: 8; bottom: parent.bottom }
        clip: true
        model: view.filtered
        boundsBehavior: Flickable.StopAtBounds
        reuseItems: true
        cacheBuffer: 600
        currentIndex: view.filtered.length > 0 ? 0 : -1
        highlightFollowsCurrentItem: false
        QQC.ScrollBar.vertical: QQC.ScrollBar { policy: QQC.ScrollBar.AsNeeded }

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Down) {
                if (list.currentIndex < list.count - 1) {
                    list.currentIndex += 1
                    list.positionViewAtIndex(list.currentIndex, ListView.Contain)
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Up) {
                if (list.currentIndex > 0) {
                    list.currentIndex -= 1
                    list.positionViewAtIndex(list.currentIndex, ListView.Contain)
                }
                event.accepted = true
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                const tool = view.filtered[list.currentIndex]
                if (tool)
                    view.launch(tool)
                event.accepted = true
            }
        }

        delegate: T.AbstractButton {
            id: row
            required property int index
            required property var modelData
            readonly property bool available: modelData.available === true
            readonly property string toolId: modelData.id
            readonly property string launcherId: modelData.launcherId || ""
            objectName: "securityToolRow"
            width: ListView.view.width - 12
            height: 84
            enabled: available
            hoverEnabled: available
            focusPolicy: Qt.NoFocus
            Accessible.name: modelData.name
            Accessible.description: modelData.description
            onClicked: view.launch(modelData)

            background: Rectangle {
                anchors.fill: parent
                anchors.margins: 1
                radius: Tokens.radiusControl
                color: row.available && row.down ? ShellTokens.pressFill
                     : row.available && row.hovered ? ShellTokens.hoverFill : "transparent"
                FocusRing {
                    radius: Tokens.radiusControl
                    shown: list.activeFocus && list.currentIndex === row.index
                }
            }

            contentItem: Item {
                Kirigami.Icon {
                    id: toolIcon
                    anchors { left: parent.left; leftMargin: 12; top: parent.top; topMargin: 12 }
                    width: 24
                    height: 24
                    source: row.modelData.icon || "applications-other"
                    color: ShellTokens.text
                    isMask: true
                    opacity: row.available ? 1 : 0.5
                }
                Column {
                    anchors { left: toolIcon.right; leftMargin: 12; right: statusArea.left; rightMargin: 10; top: parent.top; topMargin: 8 }
                    spacing: 2
                    Text {
                        objectName: "securityToolName"
                        width: parent.width
                        text: row.modelData.name
                        font: Tokens.bodyStrong
                        color: ShellTokens.text
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    Text {
                        objectName: "securityToolCategory"
                        width: parent.width
                        text: row.modelData.category
                        font: Tokens.caption
                        color: ShellTokens.textSecondary
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    Text {
                        objectName: "securityToolDescription"
                        width: parent.width
                        text: row.modelData.description
                        font: Tokens.caption
                        color: ShellTokens.textSecondary
                        wrapMode: Text.Wrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                }
                Column {
                    id: statusArea
                    anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    width: 156
                    spacing: 4
                    Text {
                        objectName: "securityToolStatus"
                        width: parent.width
                        horizontalAlignment: Text.AlignRight
                        wrapMode: Text.Wrap
                        text: row.available ? i18nd("rift_shell_start", "Included in this ISO")
                                             : i18nd("rift_shell_start", "Not included in this ISO")
                        font: Tokens.caption
                        color: ShellTokens.textSecondary
                        textFormat: Text.PlainText
                    }
                    Rectangle {
                        visible: row.available
                        anchors.right: parent.right
                        width: openLabel.implicitWidth + 20
                        height: 24
                        radius: Tokens.radiusControl
                        color: ShellTokens.accent
                        Text {
                            id: openLabel
                            objectName: "securityOpenAction"
                            anchors.centerIn: parent
                            text: i18nd("rift_shell_start", "Open")
                            font: Tokens.caption
                            color: ShellTokens.textOnAccent
                            textFormat: Text.PlainText
                        }
                    }
                }
            }
        }
    }

    Text {
        objectName: "securityEmpty"
        anchors { left: parent.left; right: parent.right; top: list.top; topMargin: 24 }
        visible: list.count === 0
        horizontalAlignment: Text.AlignHCenter
        text: i18nd("rift_shell_start", "No tools match your search.")
        font: Tokens.body
        color: ShellTokens.textSecondary
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }
}
